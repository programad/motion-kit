"""The day reel's own drawing helpers: two people of together.py drawn in the film's look one person at a time, and
the red and yellow scarves (on a hook, folded in a hand).

    python examples/day-reel/cast.py out/day-reel/cast.png      # the review sheet of these helpers
"""
import math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
import cairo
from motionkit import core as C, look, together as TG, workdesk as WD, hands as HD, figure as F


def _keep_pass(ctx, sc, keep, things=True):
    """together.paint, with only `keep` (a person of the scene, or None for the things alone) left on the layer:
    every other part is painted and then cut out of what lies under it, so the layer holds exactly the pixels where
    `keep` is seen. Contact shadows still fall from the other person's forearm onto `keep`"""
    cam = WD.Cam(sc.x0, sc.y0, sc.k, sc.view, 0.0)
    units = []
    for P in sc.people():
        units += TG.body_units(sc, P)
    after = []
    for i, th in enumerate(sc.things):
        u = TG.Unit('thing%d' % i if i else 'thing', None, (0.0, 0), th['draw'], th.get('vols', ()), th.get('shapes', ()))
        units.append(u)
        after += [(u.name, n) for n in th.get('after', ())]
    order, broken = TG.paint_order(sc, units, after)
    sc.units, sc.order, sc.broken = order, [u.name for u in order], broken
    # painted on a pixel layer of its own over the pair's box (a recording surface cannot bound a cut-out)
    xs, ys = [], []
    for b in TG.boxes(sc):
        xs += [b[0], b[2]]; ys += [b[1], b[3]]
    if sc.thing is not None:
        tx, ty = sc.screen(sc.thing['c'])[:2]
        xs.append(tx); ys.append(ty)
    pad = 0.35 * (max(ys) - min(ys))
    corners = [ctx.user_to_device(x_, y_) for x_ in (min(xs) - pad, max(xs) + pad) for y_ in (min(ys) - pad, max(ys) + pad)]
    dx0, dy0 = int(math.floor(min(p[0] for p in corners))), int(math.floor(min(p[1] for p in corners)))
    dx1, dy1 = int(math.ceil(max(p[0] for p in corners))), int(math.ceil(max(p[1] for p in corners)))
    if dx1 <= dx0 or dy1 <= dy0:
        return
    img = cairo.ImageSurface(cairo.FORMAT_ARGB32, dx1 - dx0, dy1 - dy0)
    outer = ctx
    ctx = cairo.Context(img)
    m = outer.get_matrix()
    ctx.set_matrix(cairo.Matrix(m.xx, m.yx, m.xy, m.yy, m.x0 - dx0, m.y0 - dy0))
    G = img
    done = set()
    for u in order:
        mine = (u.who is keep) if u.who is not None else (things and keep is None)
        if u.cast and u.who is not None:
            TG._cast_shadow(ctx, G, u.who, u.cast, sc)
        if not mine:
            ctx.push_group()
        if getattr(u, 'hand', None) is not None:
            P = u.who
            col = P.rig.hands[u.nm][3] if u.nm in P.rig.hands else F.hexc(P.st['palette']['skin'])
            HD.render(ctx, cam, u.hand, occluders=TG._near_shapes(u, done, sc), col=col, ss=TG.SS)
        elif u.who is None:
            u.draw(ctx, cam)
        else:
            u.draw(ctx)
        if not mine:
            pat = ctx.pop_group()
            ctx.set_operator(cairo.OPERATOR_DEST_OUT)
            ctx.set_source(pat)
            ctx.paint()
            ctx.set_operator(cairo.OPERATOR_OVER)
        done.add(u)
    img.flush()
    outer.save()
    outer.identity_matrix()
    outer.set_source_surface(img, dx0, dy0)
    outer.paint()
    outer.restore()


def pair(ctx, kind, x, y, height, t, t0, a, b, view=0.0, styled=True, **kw):
    """a together move drawn in the brand's look one person at a time (look.character traces each on its own, so
    two skins never share an ink): the farther one first, its soft shadow under the nearer one. A held thing is
    traced on its own. Returns what together.play returns"""
    sc = TG.Scene(a, b, view)
    sc.kind = kind
    TG.MOVES[kind](sc, t - t0, **kw)
    sc.solve(height / F.stature(sc.A.st), x, y)
    if ctx is not None:
        if not styled:
            TG.paint(ctx, sc)
        else:
            near = lambda P: P.rig.proj(P.rig.J['neckB'])[2]
            for P in sorted(sc.people(), key=near):
                fx, fy = P.rig.screen('ankleR')
                look.character(ctx, lambda c, P=P: _keep_pass(c, sc, P), at=(fx, y))
            if sc.things:
                look.character(ctx, lambda c: _keep_pass(c, sc, None), at=(x, y))
    return TG.result(sc, t0)


def folded_scarf(cols=('accent', 'paper')):
    """a hand_over thing: a scarf folded flat, knitted in stripes across it (cols), its fringe over the far end"""
    def draw(ctx, info):
        s = look.S()
        f0, f1, s0, s1, y0, y1 = info['box']
        cam = info['cam']
        n = 7
        for i in range(n):
            a = f0 + (f1 - f0) * i / n
            b = f0 + (f1 - f0) * (i + 1) / n
            WD.box(ctx, cam, a, b, s0, s1, y0, y1, s.col(cols[i % 2 if i not in (0, n - 1) else 0]))
    return draw


def scarf_on_hook(ctx, x, y, w, swing=0.0, cols=('primary', 'paper'), fold=0.62):
    """a knitted scarf hung over a hook at (x, y), w wide: two tails of different length fall from the hook, striped
    across, fringed at the ends; swing (radians, + toward the right) turns it about the hook"""
    s = look.S()
    c1, c2 = s.col(cols[0]), s.col(cols[1])
    L1, L2 = w * 7.2, w * 7.2 * fold
    with C.at(ctx, x, y, rot=-swing):
        for side, L, lean in ((1, L2, 0.05), (-1, L1, -0.03)):
            x0 = side * w * 0.5
            def tail(x0=x0, L=L, lean=lean):
                ctx.move_to(x0 - w * 0.5, 0)
                ctx.line_to(x0 + w * 0.5, 0)
                ctx.line_to(x0 + w * 0.5 + L * lean, L)
                ctx.line_to(x0 - w * 0.5 + L * lean, L)
                ctx.close_path()
            look.block(ctx, tail, C.mixc(c1, s.ink, 0.08 if side > 0 else 0.0), shadow=False)
            for k in range(1, 9):
                v = L * (k / 9.0)
                if k % 3 == 0:
                    C.line(ctx, [(x0 - w * 0.5 + v * lean, v), (x0 + w * 0.5 + v * lean, v)], c2, w * 0.18)
            for q in range(5):
                fx = x0 - w * 0.4 + q * w * 0.2 + L * lean
                C.line(ctx, [(fx, L), (fx + w * 0.02, L + w * 0.45)], c1, w * 0.1)
        look.block(ctx, lambda: C.rrect(ctx, -w * 1.05, -w * 0.35, w * 2.1, w * 0.7, w * 0.3), C.mixc(c1, s.paper, 0.05), shadow=False)
    return dict(box=(x - w * 1.2, y - w * 0.4, x + w * 1.2, y + L1 + w * 0.5))


def leaves(ctx, t, k, x0, x1, y0, y1, n=14, seed=1, size=18.0, speed=900.0, cols=('accent', 'primary', 'wood')):
    """autumn leaves torn off and carried across on the wind, left to right: n of them in the box (x0..x1, y0..y1),
    each tumbling on its own clock and bobbing on the gusts; k 0..1 how many are flying (the wind's strength)"""
    if k <= 0.01:
        return
    s = look.S()
    r = C.rnd(seed * 97 + 13)
    span = x1 - x0 + 4 * size
    with C.bleed():
        for i in range(int(round(n * k))):
            v = speed * r.uniform(0.7, 1.3)
            ph = r.uniform(0, 1)
            u = (t * v / span + ph) % 1.0
            lx = x0 - 2 * size + span * u
            ly = y0 + (y1 - y0) * r.uniform(0, 1) + size * 2.2 * math.sin(u * 11 + i) - size * 3 * u
            sz = size * r.uniform(0.7, 1.25)
            flip = abs(math.cos(t * r.uniform(5, 9) + i))
            col = s.col(cols[i % len(cols)]) if cols[i % len(cols)] in s.colors else look.S().col('accent')
            with C.at(ctx, lx, ly, rot=t * r.uniform(3, 7) + i, sx=1.0, sy=0.25 + 0.75 * flip):
                look.block(ctx, lambda sz=sz: (ctx.move_to(-sz, 0), ctx.curve_to(-sz * 0.4, -sz * 0.7, sz * 0.4, -sz * 0.7, sz, 0),
                                               ctx.curve_to(sz * 0.4, sz * 0.7, -sz * 0.4, sz * 0.7, -sz, 0), ctx.close_path()),
                           C.mixc(col, s.ink, 0.08), shadow=False)
                C.line(ctx, [(-sz * 0.9, 0), (sz * 0.8, 0)], C.mixc(col, s.ink, 0.35), max(1.0, sz * 0.08))


def neck_scarf(ctx, rig, cols=('accent', 'paper'), tail=0.55, lie=False):
    """a scarf wound round the neck of a solved figure.Rig (a lying one too: lie=True lays the tail along the chest):
    a thick band over the neck and one striped tail with a fringe"""
    s = look.S()
    c1, c2 = s.col(cols[0]), s.col(cols[1])
    nb, nt = rig.screen('neckB'), rig.screen('neckT')
    B, k = rig.st['build'], rig.k
    dx, dy = nt[0] - nb[0], nt[1] - nb[1]
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L                                  # up the neck
    wn = B['wNeck'] * k
    cx, cy = nb[0] + dx * 0.35, nb[1] + dy * 0.35
    ang = math.atan2(uy, ux) + math.pi / 2
    with C.at(ctx, cx, cy, rot=ang):
        look.block(ctx, lambda: C.rrect(ctx, -wn * 1.05, -wn * 0.42, wn * 2.1, wn * 0.84, wn * 0.4), c1, shadow=False)
        for q in (-0.5, 0.0, 0.5):
            C.line(ctx, [(q * wn, -wn * 0.38), (q * wn, wn * 0.38)], C.alpha(c2, 0.85), wn * 0.12)
    if tail > 0:
        hx, hy = rig.screen('hipC') if 'hipC' in rig.J else rig.screen('hipR')
        tx, ty = cx + (hx - cx) * tail, cy + (hy - cy) * tail
        w = wn * 0.8
        nx, ny = -(ty - cy), tx - cx
        nl = math.hypot(nx, ny) or 1.0
        nx, ny = nx / nl * w / 2, ny / nl * w / 2
        look.block(ctx, lambda: (ctx.move_to(cx - nx, cy - ny), ctx.line_to(cx + nx, cy + ny), ctx.line_to(tx + nx, ty + ny),
                                 ctx.line_to(tx - nx, ty - ny), ctx.close_path()), C.mixc(c1, s.ink, 0.06), shadow=False)
        for q in (0.35, 0.7):
            px, py = cx + (tx - cx) * q, cy + (ty - cy) * q
            C.line(ctx, [(px - nx, py - ny), (px + nx, py + ny)], c2, w * 0.18)
        ex, ey = (tx - cx) / (math.hypot(tx - cx, ty - cy) or 1), (ty - cy) / (math.hypot(tx - cx, ty - cy) or 1)
        for q in range(5):
            fx, fy = tx - nx + 2 * nx * (q + 0.5) / 5, ty - ny + 2 * ny * (q + 0.5) / 5
            C.line(ctx, [(fx, fy), (fx + ex * w * 0.45, fy + ey * w * 0.45)], c1, max(1.0, w * 0.1))


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'out/day-reel/cast.png'
    from motionkit import style
    style.load(os.path.join(os.path.dirname(__file__), 'brand.json'))
    s_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1800, 700)
    ctx = cairo.Context(s_)
    look.backdrop(ctx, 0.0, 'wall')
    C.rect(ctx, 0, 600, 1800, 100, look.S().col('floor'))
    for i, (kind, t, kw) in enumerate((('hug', 0.4, {}), ('hand_over', 0.6, dict(thing=folded_scarf(), size=(1.6, .7, .3))))):
        pair(ctx, kind, 400 + i * 700, 600, 500, t, 0.0, 'pop-zola', 'pop-mei', 20.0, **kw)
    scarf_on_hook(ctx, 1600, 200, 40)
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    s_.write_to_png(out)
    print(out)
