"""Doorstep delivery: the front of a house close up, a door at the top of two steps, a path, a garden at one side.

The film stands its visitor on `visitor` (on the path) and whoever answers on `resident` (in the doorway, drawn after
back() with door=1), and writes on the first parcel's `label`. dial 0: one box on the step. dial 1: a wall of boxes
across the front, evening, the porch lamp and the window lit. Anchors: door (box), resident, visitor, parcel (the
first box: x, y, w), label (box), mailbox, person_h. Options: door (0..1 opens the door).
"""
import math
from motionkit import core as C, look, amb, props, buildings as B
from motionkit.scenes import tone, hour, fit, landscape, glow, come

STANDINS = {'visitor': 'stand'}


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        ph = H * 0.44
        gy = H * 0.8                                         # the foot of the wall
        A = {'person_h': ph, 'ground': gy, 'doorx': W * 0.5, 'wall_x0': W * 0.2, 'win': (W * 0.76, gy - ph * 0.82, ph * 0.5, ph * 0.56),
             'visitor': (W * 0.32, gy + H * 0.1), 'mailbox': (W * 0.1, gy + H * 0.03), 'tree': (W * 0.07, gy), 'pot': W * 0.9}
    else:
        ph = H * 0.3
        gy = H * 0.72
        A = {'person_h': ph, 'ground': gy, 'doorx': W * 0.6, 'wall_x0': W * 0.16, 'win': (W * 0.3, gy - ph * 0.84, ph * 0.4, ph * 0.5),
             'visitor': (W * 0.3, gy + H * 0.12), 'mailbox': (W * 0.08, gy + H * 0.03), 'tree': (W * 0.02, gy), 'pot': None}
    dw, dh = ph * 0.52, ph * 1.14
    sh = ph * 0.07                                           # one step's height
    A['step_h'] = sh
    A['door'] = (A['doorx'] - dw / 2, gy - 2 * sh - dh, dw, dh)
    A['resident'] = (A['doorx'], gy - 2 * sh)
    A['parcel'] = (A['doorx'] + dw * 1.0, gy - 2 * sh, ph * 0.3)
    px, py, pw = A['parcel']
    A['label'] = (px - pw * 0.34, py - pw * 0.72 * 0.5, pw * 0.36, pw * 0.72 * 0.3)
    return A


def framings():
    """camera keys: wide (the house front), medium (the door and the visitor), close (the door), insert (the first parcel)"""
    A = layout()
    dx, dy, dw, dh = A['door']
    vx, vy = A['visitor']
    px, py, pw = A['parcel']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.3, (dx + dw / 2 + vx) / 2, dy + dh * 0.55),
            'close': fit(1.75, dx + dw / 2, dy + dh * 0.45),
            'insert': fit(3.2, px, py - pw * 0.36)}


def _eve(dial):
    return C.smooth(C.clamp(dial * 1.2))


def back(ctx, t, dial=0.0, **o):
    """the sky and garden at the side, the wall, the window, the door on its steps with the porch lamp, the path"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    e = _eve(dial)
    gy, ph = A['ground'], A['person_h']
    top, bot = hour(0.72 * e)
    sky = C.mixc(top, bot, 0.4)                                # what stands far off takes the sky's colour
    with C.bleed():
        ctx.set_source(C.lgrad(0, 0, 0, gy, [(0, top), (1, bot)]))
        ctx.rectangle(-300, -300, W + 600, H + 600); ctx.fill()
    amb.clouds(ctx, t, n=3, seed=5, col=C.mixc(s.paper, sky, 0.25 + 0.3 * e), y=(H * 0.05, H * 0.3), size=(H * 0.1, H * 0.18))
    with C.bleed():
        B.skyline(ctx, -200, A['wall_x0'] + 50, gy, ph * 0.9, seed=9, col=C.mixc(sky, s.ink, 0.2), lit=e, t=t, gap=0.3)
        B.fence(ctx, -200, A['wall_x0'] + 20, gy, ph * 0.36, col=C.mixc(s.paper, s.muted, 0.15), lit=e)
        B.tree(ctx, *A['tree'], ph * 1.5, 'round', t=t, seed=1, shadow=False, lit=e)
        # the ground: lawn, then the path that runs to the camera
        C.rect(ctx, -300, gy, W + 600, H - gy + 300, C.mixc(tone('plant'), s.ink, 0.1 + 0.3 * e))
        dxm = A['doorx']
        dw = A['door'][2]
        C.poly(ctx, [(dxm - dw * 1.2, gy), (dxm + dw * 1.2, gy), (dxm + dw * 2.6, H + 60), (dxm - dw * 3.2, H + 60)])
        C.fill(ctx, C.mixc(C.mixc(tone('floor'), s.paper, 0.3), s.ink, 0.25 * e))
        # the wall, from its corner to past the right edge, with a plinth and the eave's shade
        wx0 = A['wall_x0']
        wall = B.at_night(C.mixc(s.col(o.get('wall_col', 'paper')), s.ink, 0.04), e, 0.42)
        C.rect(ctx, wx0, -300, W - wx0 + 300, gy + 300, wall)
        ctx.set_source(C.lgrad(0, 0, 0, H * 0.3, [(0, C.alpha(s.ink, 0.22)), (1, C.alpha(s.ink, 0.0))]))
        ctx.rectangle(wx0, -300, W - wx0 + 300, H * 0.3 + 300); ctx.fill()
        C.rect(ctx, wx0, gy - ph * 0.1, W - wx0 + 300, ph * 0.1, C.mixc(wall, s.ink, 0.25))
        C.rect(ctx, wx0 - ph * 0.02, -300, ph * 0.05, gy + 300, C.mixc(wall, s.ink, 0.18))            # the corner's downpipe
    wx, wy, ww, wh = A['win']
    props.window(ctx, wx, wy, ww, wh, night=e, t=t, curtains='soft', outside=True, lit=e)
    glow(ctx, wx, wy, ww * 1.1, C.mixc(s.accent, s.paper, 0.45), 0.22 * e)
    # the steps, the frame, the hall, the door leaf
    dx, dy, dw, dh = A['door']
    sh = A['step_h']
    for i, k in enumerate((3.0, 2.6)):
        st = lambda i=i, k=k: C.rrect(ctx, dx + dw / 2 - dw * k / 2, gy - sh * (i + 1), dw * k, sh + 2, sh * 0.15)
        look.block(ctx, st, C.mixc(C.mixc(s.paper, s.muted, 0.35), s.ink, 0.1 * i + 0.2 * e), shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, dx - dw * 0.09, dy - dw * 0.09, dw * 1.18, dh + dw * 0.09, dw * 0.04), B.at_night(C.mixc(s.paper, s.muted, 0.15), e, 0.3), shadow=False)
    op = C.smooth(C.clamp(o.get('door', 0.0)))
    hall = C.mixc(C.mixc(s.ink, wall, 0.25), C.mixc(s.accent, s.paper, 0.45), 0.55 * max(op, 0.0) * (0.5 + 0.5 * e))
    C.rect(ctx, dx, dy, dw, dh, hall)
    leaf = dw * (1 - 0.82 * op)
    dc = B.at_night(o.get('door_col', 'primary'), e, 0.3)          # the porch lamp is on it
    C.rect(ctx, dx, dy, leaf, dh, dc)
    for (py0, ph0) in ((0.06, 0.36), (0.48, 0.44)):
        C.rect(ctx, dx + leaf * 0.14, dy + dh * py0, leaf * 0.72, dh * ph0, C.alpha(s.ink, 0.12), leaf * 0.05)
    C.circle(ctx, dx + leaf * 0.86, dy + dh * 0.52, dw * 0.035, tone('metal'))
    C.rect(ctx, dx + leaf * 0.3, dy + dh * 0.44, leaf * 0.4, dh * 0.018, tone('metal'), dh * 0.006)     # the letter slot
    # the porch lamp and a plant in a pot beside the door
    lx, ly = dx + dw * 1.34, dy + dh * 0.2
    C.rect(ctx, lx - dw * 0.045, ly - dw * 0.07, dw * 0.09, dw * 0.14, C.mixc(C.mixc(s.ink, s.muted, 0.3), C.mixc(s.accent, s.paper, 0.45), e), dw * 0.02)
    C.rect(ctx, lx - dw * 0.06, ly - dw * 0.1, dw * 0.12, dw * 0.035, C.mixc(s.ink, s.muted, 0.3), dw * 0.01)
    glow(ctx, lx, ly, ph * 0.5, C.mixc(s.accent, s.paper, 0.45), 0.4 * e * (0.94 + 0.06 * C.wob(t, 0.5)))
    if A['pot'] is not None:
        props.plant(ctx, A['pot'], gy, ph * 0.5, 'leafy', pot='accent', t=t)
    mx, my = A['mailbox']
    with C.bleed():
        props.mailbox(ctx, mx, my, ph * 0.62, col='accent', flag=C.clamp(dial * 3))
    # the mat
    C.rect(ctx, dx + dw * 0.1, gy - 2 * sh - dw * 0.02, dw * 0.8, dw * 0.035, C.mixc(tone('wood'), s.ink, 0.2), dw * 0.01)


def front(ctx, t, dial=0.0, **o):
    """the delivery: one box on the step, then with the dial a wall of boxes that stacks up across the front"""
    W, H = C.W, C.H
    A = layout()
    d = C.clamp(dial)
    ph = A['person_h']
    px, py, pw = A['parcel']
    card = B.at_night(C.mixc(tone('wood'), look.S().paper, 0.38), _eve(dial), 0.3)
    props.parcel(ctx, px, py, pw, col=card)
    if d <= 0.01:
        return
    # rows of boxes from the bottom of the frame up, each arriving after the one under it, to the right of the visitor
    bw = ph * 0.34
    x0 = A['visitor'][0] + ph * 0.42
    cols_ = int((W - x0) / bw) + 2
    rows_ = 5
    r = C.rnd(77)
    with C.bleed():
        for j in range(rows_):
            for i in range(cols_):
                jit = r.uniform(-0.06, 0.06)
                hgt = bw * r.uniform(0.62, 0.8)
                order = (j * cols_ + (i * 5) % cols_) / (rows_ * cols_)
                k = C.out_back(come(d, (order * 1.25 + 0.17) / 1.5, 0.12))
                bx = x0 + (i + 0.5 + jit + 0.35 * (j % 2)) * bw
                by = H * 1.02 - j * bw * 0.72
                if k > 0.01:
                    with C.grow_from(ctx, bx, by, k):
                        props.parcel(ctx, bx, by, bw * 0.98, hgt + bw * 0.04, col=card, rot=jit * 0.5, label=(i + j) % 3 == 0, shadow=False)
