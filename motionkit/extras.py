"""Extras: the plain people of a place (a queue, a waiting room, a bus, a far table), who have no face, so the film's own
cast (figure.py) stays the only one with a story. They stand and sit on real floors and seats, breathe a little, and are
drawn with the brand's colours only.

    extras.stander(ctx, x, floor_y, height, extras.clothes(i), t, i, view='back')     # 'front', 'back', 'side'
    extras.sitter(ctx, x, seat_y, height, extras.clothes(i), t, i, kind='phone')      # 'mag', 'cap', 'window', 'down'
    python -m motionkit.extras --sheet out/extras.png                                 # every one of them, to look at
"""
import math

from . import core as C, look

VIEWS = ('front', 'back', 'side')             # how a stander is seen
KINDS = ('phone', 'mag', 'cap', 'window', 'down')     # what a sitter does


def clothes(i, k=0.35):
    """the i-th extra's clothes: muted, with a hint (k) of one of the brand's colours"""
    s = look.S()
    return (s.muted, C.mixc(s.muted, s.primary, k), C.mixc(s.muted, s.accent, k), C.mixc(s.muted, s.secondary, k))[i % 4]


def _skin(seed):
    s = look.S()
    return C.mixc(s.colors.get('skin', C.mixc(s.paper, s.accent, 0.3)), s.ink, 0.13 * (seed % 3))


def _hair(seed):
    s = look.S()
    return C.mixc(s.ink, (s.muted, s.accent, s.ink)[seed % 3], 0.3)


def _shoe():
    s = look.S()
    return C.mixc(s.ink, s.muted, 0.2)


def _fade(c, hazy, haze):
    return c if haze is None or hazy <= 0 else C.mixc(c, haze, hazy)


def stander(ctx, x, y, h, col, t=0.0, seed=0, view='front', face=1, hold=None, sway=None, hazy=0.0, haze=None, shadow=True,
            arms=True, down=0.0):
    """an extra standing with the feet at (x, y), h tall: seen from the front with the head down over a phone, from the
    back (hold: a point one hand reaches up to, a strap), or from the side (face 1 looks right, -1 left). Leans a little
    with its own clock (or by `sway` radians). haze and hazy 0..1 pale it toward a wall's colour (a row further back). `down`
    (a part of h) lowers the body over feet that stay: someone getting up from a chair behind a desk"""
    s = look.S()
    f = lambda c: _fade(c, hazy, haze)
    col = f(col)
    ink = f(s.ink)
    dark, sleeve = C.mixc(col, ink, 0.35), C.mixc(col, ink, 0.12)
    skin, hair, shoe = f(_skin(seed)), f(_hair(seed)), f(_shoe())
    lean = 0.008 * math.sin(t * 0.5 + seed) if sway is None else sway
    if shadow:
        C.soft_shadow(ctx, x, y, h * 0.16, h * 0.02, 0.18 * (1 - hazy))
    body = lambda x0, w: look.block(ctx, lambda: C.rrect(ctx, x0, -h * 0.82, w, h * 0.4, h * 0.08), col, shadow=False, outline=False)
    with C.at(ctx, x, y, rot=lean):
        if view == 'side':
            ctx.scale(1 if face >= 0 else -1, 1)
            C.line(ctx, [(h * 0.03, -h * (0.73 - down)), (h * 0.055, -h * (0.6 - down)), (h * 0.09, -h * (0.5 - down))], C.mixc(col, ink, 0.28), h * 0.045)    # the far arm
            for q in (1, -1):                                  # the far leg half a step ahead
                leg = C.mixc(dark, ink, 0.2 * (q > 0))
                C.rect(ctx, q * h * 0.026 - h * 0.036, -h * (0.47 - down), h * 0.072, h * (0.45 - down), leg, h * 0.025)
                C.rect(ctx, q * h * 0.026 - h * 0.04, -h * 0.03, h * 0.115, h * 0.03, shoe, h * 0.012)
            ctx.translate(0, h * down)
            body(-h * 0.092, h * 0.184)
            C.line(ctx, [(-h * 0.01, -h * 0.74), (-h * 0.03, -h * 0.6), (h * 0.0, -h * 0.47)], sleeve, h * 0.05)
            C.circle(ctx, h * 0.003, -h * 0.455, h * 0.025, skin)
            C.rect(ctx, -h * 0.03, -h * 0.85, h * 0.06, h * 0.06, skin, h * 0.015)
            _side_head(ctx, h * 0.012, -h * 0.905, h * 0.082, skin, hair)
            return
        for q in (-1, 1):
            C.rect(ctx, q * h * 0.05 - h * 0.035, -h * (0.47 - down), h * 0.07, h * (0.45 - down), dark, h * 0.025)
            C.rect(ctx, q * h * 0.05 - h * 0.045, -h * 0.03, h * 0.09, h * 0.03, shoe, h * 0.012)
        ctx.translate(0, h * down)
        if view == 'back':
            if hold is not None:                               # the raised arm, behind the shoulder
                hx, hy = hold[0] - x, hold[1] - y
                C.line(ctx, [(h * 0.1, -h * 0.78), (C.mix(h * 0.1, hx, 0.5) + h * 0.03, C.mix(-h * 0.78, hy, 0.5)), (hx, hy + h * 0.02)], sleeve, h * 0.05)
            body(-h * 0.13, h * 0.26)
            for q in (-1,) if hold is not None else (-1, 1):
                C.line(ctx, [(q * h * 0.12, -h * 0.76), (q * h * 0.135, -h * 0.6), (q * h * 0.12, -h * 0.47)], sleeve, h * 0.05)
                C.circle(ctx, q * h * 0.118, -h * 0.45, h * 0.023, skin)
            if hold is not None:
                C.circle(ctx, hx, hy + h * 0.02, h * 0.028, skin)
            C.rect(ctx, -h * 0.035, -h * 0.84, h * 0.07, h * 0.04, skin, h * 0.015)
            C.circle(ctx, 0, -h * 0.9, h * 0.088, hair)
            return
        body(-h * 0.13, h * 0.26)
        if arms:
            for q in (-1, 1):
                C.line(ctx, [(q * h * 0.12, -h * 0.76), (q * h * 0.13, -h * 0.6), (q * h * 0.03, -h * 0.55)], sleeve, h * 0.05)
            C.circle(ctx, 0, -h * 0.55, h * 0.026, skin)
            C.rect(ctx, -h * 0.028, -h * 0.6, h * 0.056, h * 0.065, shoe, h * 0.01)
        C.circle(ctx, 0, -h * 0.89, h * 0.085, skin)
        ctx.new_path(); ctx.arc(0, -h * 0.888, h * 0.0865, math.pi * 0.93, math.pi * 2.07); ctx.close_path(); C.fill(ctx, hair)
        C.circle(ctx, 0, -h * 0.905, h * 0.08, hair)


def _side_head(ctx, x, y, r, skin, hair):
    """a head seen from the side looking right, no face: the skin, the hair over the top and the back, an ear under it"""
    C.circle(ctx, x, y, r, skin)
    C.circle(ctx, x + r * 0.95, y + r * 0.22, r * 0.15, skin)                      # just the tip of a nose
    ctx.new_path()
    ctx.arc(x, y, r * 1.05, math.pi * 0.62, math.pi * 1.86)                        # the nape, the back, the crown, the fringe
    ctx.curve_to(x + r * 0.62, y - r * 0.2, x + r * 0.2, y - r * 0.3, x + r * 0.12, y + r * 0.02)
    ctx.curve_to(x + r * 0.05, y + r * 0.35, x - r * 0.2, y + r * 0.5, x - r * 0.4, y + r * 0.97)
    ctx.close_path(); C.fill(ctx, hair)


def sitter(ctx, x, top, h, col, t=0.0, seed=0, kind='phone', tap=0.0, sway=0.0, drop=0.2, view='front', face=1):
    """an extra on a seat whose top is at y = top, h its height standing: bowed over a phone ('phone'), behind a magazine
    ('mag'), under a cap ('cap'), turned to a window behind ('window') or just looking down ('down': at a laptop, a plate). The feet stand `drop` of h under the seat; tap
    0..1 taps one of them. view='side' (face 1 looks right): at a table, a hand on it"""
    s = look.S()
    dark, sleeve = C.mixc(col, s.ink, 0.35), C.mixc(col, s.ink, 0.1)
    skin, hair, shoe = _skin(seed), _hair(seed), _shoe()
    fy = h * drop
    with C.at(ctx, x, top):
        if view == 'side':
            ctx.scale(1 if face >= 0 else -1, 1)
            C.line(ctx, [(0, -h * 0.02), (h * 0.17, -h * 0.02), (h * 0.18, fy - h * 0.04)], dark, h * 0.07)        # the thigh, the shin
            C.rect(ctx, h * 0.14, fy - h * 0.03, h * 0.11, h * 0.03, shoe, h * 0.012)
            with C.at(ctx, 0, 0, rot=0.05 + sway):
                look.block(ctx, lambda: C.rrect(ctx, -h * 0.085, -h * 0.35, h * 0.17, h * 0.37, h * 0.07), col, shadow=False, outline=False)
                C.line(ctx, [(h * 0.0, -h * 0.28), (h * 0.06, -h * 0.15), (h * 0.17, -h * 0.2)], sleeve, h * 0.048)
                C.circle(ctx, h * 0.19, -h * 0.208, h * 0.025, skin)
                C.rect(ctx, -h * 0.025, -h * 0.38, h * 0.06, h * 0.06, skin, h * 0.015)
                _side_head(ctx, h * 0.015, -h * 0.435, h * 0.08, skin, hair)
            return
        for q in (-1, 1):                                       # shins and shoes; one foot taps when impatient
            lift = h * 0.025 * max(0.0, math.sin(t * 9 + seed)) * tap if q == 1 else 0.0
            C.rect(ctx, q * h * 0.055 - h * 0.032, h * 0.01, h * 0.064, fy - h * 0.02 - lift, dark, h * 0.02)
            C.rect(ctx, q * h * 0.055 - h * 0.042, fy - h * 0.03 - lift, h * 0.084, h * 0.03, shoe, h * 0.012)
        ctx.rotate(sway)
        look.block(ctx, lambda: C.rrect(ctx, -h * 0.1, -h * 0.03, h * 0.2, h * 0.06, h * 0.025), dark, shadow=False, outline=False)   # the knees
        look.block(ctx, lambda: C.rrect(ctx, -h * 0.125, -h * 0.37, h * 0.25, h * 0.36, h * 0.07), col, shadow=False, outline=False)
        nod = 0.03 * math.sin(t * 0.6 + seed)
        hy, hr = -h * 0.44, h * 0.085
        arms = lambda pts, c=sleeve: [C.line(ctx, [(q * h * u, h * v) for u, v in pts], c, h * 0.05) for q in (-1, 1)]
        if kind == 'window':                                    # turned to the window: we see the back of the head
            C.rect(ctx, -h * 0.03, -h * 0.4, h * 0.06, h * 0.05, skin, h * 0.015)
            C.circle(ctx, h * 0.07, -h * 0.44, h * 0.022, skin)                    # an ear, under the hair
            C.circle(ctx, -h * 0.01, -h * 0.45, h * 0.086, hair)
            arms([(0.115, -0.33), (0.12, -0.17), (0.05, -0.1)])
        elif kind == 'mag':                                     # a magazine held up, the face behind it
            C.circle(ctx, 0, hy, hr, skin)
            ctx.new_path(); ctx.arc(0, hy, hr * 1.04, math.pi * 1.05, math.pi * 1.95); ctx.close_path(); C.fill(ctx, hair)
            arms([(0.12, -0.32), (0.11, -0.24), (0.1, -0.36)])
            mw, mh = h * 0.17, h * 0.2
            with C.at(ctx, 0, -h * 0.38, rot=nod * 0.5):
                for q in (-1, 1):
                    C.poly(ctx, [(0, -mh * 0.45), (q * mw, -mh * 0.5), (q * mw, mh * 0.5), (0, mh * 0.45)])
                    C.fill(ctx, C.mixc((s.accent, s.secondary, s.soft)[seed % 3], s.paper, 0.15 + 0.15 * (q > 0)))
                C.line(ctx, [(0, -mh * 0.45), (0, mh * 0.45)], C.alpha(s.ink, 0.2), h * 0.006)
                for q in (-1, 1):
                    C.circle(ctx, q * mw * 0.98, mh * 0.2, h * 0.022, skin)
        else:                                                   # bowed over a phone (or a cap pulled down)
            with C.at(ctx, 0, hy + h * 0.035, rot=nod):       # the crown to the camera, the face down out of sight
                C.circle(ctx, 0, 0, hr, skin)
                if kind == 'cap':
                    cc = (s.primary, s.accent, s.secondary)[seed % 3]
                    ctx.new_path(); ctx.arc(0, 0, hr * 1.05, math.pi, 0); C.fill(ctx, cc)
                    C.rect(ctx, -hr * 1.2, -hr * 0.05, hr * 2.4, hr * 0.32, C.mixc(cc, s.ink, 0.25), hr * 0.15)
                else:
                    ctx.new_path(); ctx.arc(0, hr * 0.02, hr * 1.02, math.pi * 0.9, math.pi * 2.1); ctx.close_path(); C.fill(ctx, hair)
                    C.circle(ctx, 0, -hr * 0.12, hr * 0.98, hair)
                    C.line(ctx, [(-hr * 0.2, -hr * 0.55), (hr * 0.05, hr * 0.1)], C.alpha(s.paper, 0.12), hr * 0.12)   # the parting's sheen
            arms([(0.12, -0.32), (0.12, -0.17), (0.035, -0.11)])   # the arms come in to the hands at the lap
            C.circle(ctx, 0, -h * 0.11, h * 0.028, skin)
            if kind == 'phone':
                C.rect(ctx, -h * 0.03, -h * 0.16, h * 0.06, h * 0.07, shoe, h * 0.01)
                from . import scenes
                scenes.glow(ctx, 0, -h * 0.17, h * 0.12, scenes.tone('glow'), 0.25 + 0.1 * math.sin(t * 1.3 + seed))


def sheet(path, brand=None):
    """every extra side by side on one floor, to look at"""
    import cairo
    from . import style
    from .scenes import ROOT
    import os
    style.load(brand or os.path.join(ROOT, 'examples', 'blank', 'brand.json'))
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, 1920, 620)
    ctx = cairo.Context(surf)
    s = look.S()
    C.rect(ctx, 0, 0, 1920, 620, C.mixc(s.paper, s.secondary, 0.08))
    C.rect(ctx, 0, 520, 1920, 100, C.mixc(s.paper, s.ink, 0.18))
    h, y = 430, 540
    n = 0
    for v, kw in (('front', {}), ('back', {}), ('back', dict(hold=True)), ('side', {}), ('side', dict(face=-1))):
        x = 84 + 168 * n
        if 'hold' in kw:
            kw = dict(hold=(x - 40, 60))
        stander(ctx, x, y, h, clothes(n + 1), 1.0, n, view=v, **kw)
        n += 1
    for k in KINDS + ('side',):
        x, top = 92 + 168 * n, y - h * 0.24
        C.rect(ctx, x - 55, top, 110, 14, C.mixc(s.ink, s.muted, 0.5), 5)
        C.rect(ctx, x - 45, top + 14, 12, y - top - 14, C.mixc(s.ink, s.muted, 0.5))
        C.rect(ctx, x + 33, top + 14, 12, y - top - 14, C.mixc(s.ink, s.muted, 0.5))
        sitter(ctx, x, top, h, clothes(n + 1), 1.0, n, kind='phone' if k == 'side' else k, view='side' if k == 'side' else 'front', drop=0.24)
        n += 1
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    surf.write_to_png(path)
    return path


def main(argv=None):
    """python -m motionkit.extras --sheet out/extras.png [--brand brand.json]"""
    import argparse
    ap = argparse.ArgumentParser(prog='python -m motionkit.extras', description=main.__doc__)
    ap.add_argument('--sheet', default='out/extras.png', help='where to write the picture')
    ap.add_argument('--brand', default=None, help='a brand.json (default: examples/blank)')
    a = ap.parse_args(argv)
    print(sheet(a.sheet, a.brand))


if __name__ == '__main__':
    main()
