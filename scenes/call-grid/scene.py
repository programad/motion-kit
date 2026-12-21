"""Video call grid: a call window filled with tiles, each a small room of its own, and a toolbar along the bottom.

The film draws one person in each tile between back() and front(): `face<i>` is the middle of the chest's lower edge
and `person_h` the bust's height; `camera_on(i, dial)` says whether to draw them at all. front() lays the call on
top: cameras that went off, a frozen tile, mute marks, and a ring round `speaker=i`. dial 0: everyone on camera.
dial 1: most cameras off, one tile frozen. Anchors: tile0..tile5 (boxes), face0..face5, toolbar (box), person_h.
"""
import math
from motionkit import core as C, look, props
from motionkit.scenes import tone, fit, landscape, come

N = 6
OFF_ORDER = (4, 1, 5, 2)        # which cameras go off first as the dial rises
FROZEN = 3                      # the tile that freezes near the end


def _grid():
    return (3, 2) if landscape() else (2, 3)


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    m = max(W, H) * 0.045                                     # inside the safe area on both screen shapes
    bar = H * (0.08 if landscape() else 0.055)
    cols, rows = _grid()
    gap = m * 0.5
    gw, gh = W - 2 * m, H - 2 * m - bar - gap
    tw, th = (gw - gap * (cols - 1)) / cols, (gh - gap * (rows - 1)) / rows
    A = {'toolbar': (m, H - m - bar, W - 2 * m, bar), 'person_h': th * 0.72, 'tile_w': tw, 'tile_h': th}
    for i in range(N):
        c, r = i % cols, i // cols
        x, y = m + c * (tw + gap), m + r * (th + gap)
        A[f'tile{i}'] = (x, y, tw, th)
        A[f'face{i}'] = (x + tw * (0.5 + 0.06 * math.sin(i * 2.1)), y + th - A['person_h'] * 0.08)
    return A


STANDINS = {f'face{i}': 'bust' for i in range(N)}
SHEET = {'wide': {'speaker': 0}, 'close': {'speaker': 0}}


def framings():
    """camera keys: wide (the whole grid), close (one tile), insert (the toolbar)"""
    A = layout()
    x, y, w, h = A['tile0']
    bx, by, bw, bh = A['toolbar']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'close': fit(min(C.W / w, C.H / h) * 0.98, x + w / 2, y + h / 2),
            'insert': fit(min(2.2, C.W / (bw * 0.6)), bx + bw / 2, by + bh / 2)}


def clip_tile(ctx, i):
    """draw only inside tile i: `with clip_tile(ctx, i): person(...)`"""
    x, y, w, h = layout()[f'tile{i}']
    return C.clip(ctx, lambda: C.rrect(ctx, x, y, w, h, 16))


def camera_on(i, dial):
    """is tile i's camera on at this dial? (the film skips drawing that person when it is not)"""
    if i in OFF_ORDER:
        return dial < 0.25 + 0.17 * OFF_ORDER.index(i)
    return True


def _off_k(i, dial):
    if i not in OFF_ORDER:
        return 0.0
    t0 = 0.25 + 0.17 * OFF_ORDER.index(i)
    return C.smooth(C.clamp((dial - t0 + 0.04) / 0.08))


WALLS = ('soft', 'secondary', 'accent', 'primary', 'muted', 'paper')


def _room(ctx, i, x, y, w, h, t):
    """what is behind person i: six homes made of the kit's own furniture, standing on floors below the picture's edge"""
    s = look.S()
    wall = C.mixc(s.col(WALLS[i]), s.paper, 0.45)
    C.rect(ctx, x, y, w, h, wall)
    u = min(w, h)
    low = y + h * 1.1                                         # the floor, out of the picture
    if i == 0:                                                # a bookcase and a lamp to read by
        props.bookshelf(ctx, x + w * 0.17, low, min(w * 0.3, u * 0.55), h * 0.98, rows=5, fill=0.9, seed=4, shadow=False)
        props.floor_lamp(ctx, x + w * 0.88, low, h * 0.86, lit=0.7, col='accent', t=t, shadow=False)
    elif i == 1:                                              # a window with a draught in its curtains
        props.window(ctx, x + w * 0.76, y + h * 0.36, w * 0.28, h * 0.44, t=t + 7, curtains='accent')
        props.plant(ctx, x + w * 0.13, low, u * 0.72, 'snake', pot='primary', t=t, seed=1, shadow=False)
    elif i == 2:                                              # two pictures and a big plant
        props.picture(ctx, x + w * 0.2, y + h * 0.3, u * 0.36, u * 0.28, 'hills')
        props.picture(ctx, x + w * 0.76, y + h * 0.2, u * 0.2, u * 0.24, 'abstract', frame='ink')
        props.plant(ctx, x + w * 0.88, low, u * 0.74, 'leafy', col='secondary', pot='primary', t=t, seed=3, shadow=False)
    elif i == 3:                                              # a shelf of records and a guitar
        for k in range(2):
            sy = y + h * (0.27 + 0.24 * k)
            C.rect(ctx, x + w * 0.05, sy, w * 0.27, u * 0.022, C.mixc(tone('wood'), s.ink, 0.1), u * 0.006)
            props.binders(ctx, x + w * 0.065, sy, w * (0.24 if k else 0.16), u * 0.15, seed=9 + k, tilt=k == 0)
        props.plant(ctx, x + w * 0.27, y + h * 0.27, u * 0.13, 'succulent', pot='soft', t=t, seed=5, shadow=False)
        props.guitar(ctx, x + w * 0.88, low, h * 0.86, col='accent', t=t, shadow=False)
    elif i == 4:                                              # calling from the kitchen
        props.fridge(ctx, x + w * 0.14, low, h * 1.0, col='paper', notes=4, seed=2, t=t, shadow=False)
        sy = y + h * 0.3
        C.rect(ctx, x + w * 0.66, sy, w * 0.3, u * 0.022, C.mixc(tone('wood'), s.ink, 0.1), u * 0.006)
        for k, c in enumerate(('primary', 'paper', 'accent')):
            props.cup(ctx, x + w * 0.72 + k * w * 0.08, sy, u * 0.085, c, steam=0.0, t=t)
        props.pendant(ctx, x + w * 0.5, y - u * 0.02, u * 0.13, u * 0.17, lit=0.5, col='accent', t=t + i)
    else:                                                     # a spare room with a board and a clock
        bb = props.whiteboard(ctx, x + w * 0.22, y + h * 0.32, w * 0.34, h * 0.36)['board']
        pts = [(bb[0] + bb[2] * (0.1 + 0.2 * k), bb[1] + bb[3] * v) for k, v in enumerate((0.8, 0.55, 0.62, 0.35, 0.2))]
        C.line(ctx, pts, s.primary, u * 0.014)
        C.line(ctx, [(bb[0] + bb[2] * 0.06, bb[1] + bb[3] * 0.1), (bb[0] + bb[2] * 0.06, bb[1] + bb[3] * 0.9), (bb[0] + bb[2] * 0.94, bb[1] + bb[3] * 0.9)], C.alpha(s.ink, 0.5), u * 0.009)
        props.wall_clock(ctx, x + w * 0.8, y + h * 0.22, u * 0.09, 10.2, t)
        props.plant(ctx, x + w * 0.88, low, u * 0.6, 'snake', pot='accent', t=t, seed=8, shadow=False)
    # the light of the room breathes, and the room is a little out of focus behind its person: paler than the cast
    C.rect(ctx, x, y, w, h, C.alpha(wall, 0.2 + 0.03 * C.wob(t, 0.25, i)))
    ctx.set_source(C.lgrad(0, y, 0, y + h, [(0, C.alpha(s.paper, 0.1)), (0.5, C.alpha(s.paper, 0.0)), (1, C.alpha(s.ink, 0.14))]))
    ctx.rectangle(x, y, w, h); ctx.fill()


def back(ctx, t, dial=0.0, **o):
    """the call window and every tile's own room, furnished with the kit's props"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, C.mixc(s.ink, tone('night'), 0.3))
    for i in range(N):
        x, y, w, h = A[f'tile{i}']
        with C.clip(ctx, lambda x=x, y=y, w=w, h=h: C.rrect(ctx, x, y, w, h, 16)):
            _room(ctx, i, x, y, w, h, t)


def _icon(ctx, kind, x, y, r, col, off=0.0):
    """a control's sign, r half its height: 'mic', 'cam', 'share', 'chat', 'end'. off 0..1 draws the bar across it"""
    lw = r * 0.2
    if kind == 'mic':
        C.rect(ctx, x - r * 0.3, y - r * 0.95, r * 0.6, r * 1.1, col, r * 0.3)
        ctx.new_path(); ctx.arc(x, y - r * 0.15, r * 0.55, 0.1, math.pi - 0.1); C.stroke(ctx, col, lw)
        C.line(ctx, [(x, y + r * 0.4), (x, y + r * 0.8)], col, lw)
        C.line(ctx, [(x - r * 0.35, y + r * 0.85), (x + r * 0.35, y + r * 0.85)], col, lw)
    elif kind == 'cam':
        C.rect(ctx, x - r * 0.95, y - r * 0.55, r * 1.25, r * 1.1, col, r * 0.22)
        C.poly(ctx, [(x + r * 0.42, y - r * 0.08), (x + r * 0.95, y - r * 0.5), (x + r * 0.95, y + r * 0.5), (x + r * 0.42, y + r * 0.08)]); C.fill(ctx, col)
    elif kind == 'share':
        ctx.new_path(); C.rrect(ctx, x - r * 0.9, y - r * 0.65, r * 1.8, r * 1.2, r * 0.18); C.stroke(ctx, col, lw)
        C.line(ctx, [(x, y + r * 0.3), (x, y - r * 0.32)], col, lw)
        C.line(ctx, [(x - r * 0.28, y - r * 0.08), (x, y - r * 0.36), (x + r * 0.28, y - r * 0.08)], col, lw)
        C.line(ctx, [(x - r * 0.4, y + r * 0.85), (x + r * 0.4, y + r * 0.85)], col, lw)
    elif kind == 'chat':
        C.rect(ctx, x - r * 0.9, y - r * 0.75, r * 1.8, r * 1.2, col, r * 0.35)
        C.poly(ctx, [(x - r * 0.45, y + r * 0.35), (x + r * 0.05, y + r * 0.35), (x - r * 0.5, y + r * 0.9)]); C.fill(ctx, col)
    else:                                                     # a handset lying down
        ctx.new_path(); ctx.arc(x, y + r * 0.75, r * 0.95, math.pi * 1.2, math.pi * 1.8); C.stroke(ctx, col, r * 0.42, cap_round=False)
        for q in (-1, 1):
            with C.at(ctx, x + q * r * 0.76, y + r * 0.2, rot=q * 0.62):
                C.rect(ctx, -r * 0.24, -r * 0.24, r * 0.48, r * 0.52, col, r * 0.12)
    if off > 0.01:
        a, b = (x - r * 0.8, y - r * 0.8), (x + r * 0.8, y + r * 0.8)
        C.line(ctx, [a, (C.mix(a[0], b[0], off), C.mix(a[1], b[1], off))], col, lw * 1.2)


def front(ctx, t, dial=0.0, speaker=None, **o):
    """the call over the people: cameras off, the frozen tile, mute marks, the speaker's ring, the toolbar"""
    import cairo
    s = look.S()
    A = layout()
    W, H = C.W, C.H
    ctx.save()                                                # the window between the tiles hides anything that spills
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    ctx.new_path()
    with C.bleed():
        ctx.rectangle(-300, -300, W + 600, H + 600)
        for i in range(N):
            C.rrect(ctx, *A[f'tile{i}'], 16)
        C.fill(ctx, C.mixc(s.ink, tone('night'), 0.3))
    ctx.restore()
    for i in range(N):
        x, y, w, h = A[f'tile{i}']
        k = _off_k(i, dial)
        if k > 0.01:                                          # camera off: a dark tile with a round avatar
            C.rect(ctx, x, y, w, h, C.alpha(C.mixc(s.ink, tone('night'), 0.4), k), 16)
            C.circle(ctx, x + w / 2, y + h / 2, h * 0.17 * k, C.alpha(s.col(('primary', 'secondary', 'accent', 'soft')[i % 4]), k))
            C.circle(ctx, x + w / 2, y + h * 0.45, h * 0.05 * k, C.alpha(s.paper, 0.7 * k))
            C.oval(ctx, x + w / 2, y + h * 0.57, h * 0.08 * k, h * 0.04 * k); C.fill(ctx, C.alpha(s.paper, 0.7 * k))
        if i == FROZEN and dial > 0.8:                        # the frozen tile: grey veil, torn bands creeping down, a
            f = C.smooth(C.clamp((dial - 0.8) * 8))           # spinner
            C.rect(ctx, x, y, w, h, C.alpha(s.muted, 0.45 * f), 16)
            r = C.rnd(6)
            for b in range(4):
                u = (r.random() + t * r.uniform(0.12, 0.4)) % 1.0
                C.rect(ctx, x, y + u * h * 0.94, w, r.uniform(4, h * 0.05), C.alpha(s.paper, 0.35 * f * C.clamp(4 * math.sin(math.pi * u))))
            ctx.new_path(); ctx.arc(x + w / 2, y + h / 2, h * 0.08, t * 6, t * 6 + 4.2)
            C.stroke(ctx, C.alpha(s.paper, f), 7)
        q = C.clamp(dial) * 6                                 # who is muted changes six times, each mark turning over
        muted = C.mix((i + int(q)) % 3 == 0, (i + int(q) + 1) % 3 == 0, C.smooth(C.clamp((q % 1.0 - 0.7) / 0.35 + 0.5)))
        px, py = x + w * 0.06, y + h - h * 0.1
        C.rect(ctx, px, py - h * 0.035, w * 0.28, h * 0.07, C.alpha(s.ink, 0.55), h * 0.035)
        C.rect(ctx, px + h * 0.085, py - h * 0.008, w * 0.15, h * 0.016, C.alpha(s.paper, 0.7), 3)
        C.circle(ctx, px + h * 0.035, py, h * 0.032, C.mixc(tone('ok'), tone('alarm'), muted))
        _icon(ctx, 'mic', px + h * 0.035, py, h * 0.019, s.paper, off=muted)
        if speaker == i:
            a = 0.6 + 0.4 * math.sin(t * 7)
            look.ink(ctx, lambda x=x, y=y, w=w, h=h: C.rrect(ctx, x + 3, y + 3, w - 6, h - 6, 14), lw=7, col=C.alpha(s.secondary, a))
        look.ink(ctx, lambda x=x, y=y, w=w, h=h: C.rrect(ctx, x, y, w, h, 16), lw=3)
    # toolbar
    bx, by, bw, bh = A['toolbar']
    look.block(ctx, lambda: C.rrect(ctx, bx, by, bw, bh, bh / 2), C.mixc(s.ink, tone('night'), 0.25), shadow=False)
    nb = 5
    for k in range(nb):
        cx = bx + bw / 2 + (k - (nb - 1) / 2) * bh * 1.2
        col = C.mixc(C.mixc(s.paper, s.ink, 0.3), tone('alarm'), 1.0 if k == nb - 1 else come(dial, 0.53) if k == 0 else 0.0)
        C.circle(ctx, cx, by + bh / 2, bh * 0.32, col)
        hot = 1.0 if k == nb - 1 else come(dial, 0.53) if k == 0 else 0.0
        _icon(ctx, ('mic', 'cam', 'share', 'chat', 'end')[k], cx, by + bh / 2, bh * 0.15, C.mixc(C.mixc(s.ink, s.muted, 0.15), s.paper, hot), off=hot if k == 0 else 0.0)
