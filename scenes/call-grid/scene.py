"""Video call grid: a call window filled with tiles, each a small room of its own, and a toolbar along the bottom.

The film draws one person in each tile between back() and front(): `face<i>` is the middle of the chest's lower edge
and `person_h` the bust's height; `camera_on(i, dial)` says whether to draw them at all. front() lays the call on
top: cameras that went off, a frozen tile, mute marks, and a ring round `speaker=i`. dial 0: everyone on camera.
dial 1: most cameras off, one tile frozen. Anchors: tile0..tile5 (boxes), face0..face5, toolbar (box), person_h.
"""
import math
from motionkit import core as C, look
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


def back(ctx, t, dial=0.0, **o):
    """the call window and every tile's own room: a wall colour, a shelf or a window or a poster, a lamp"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, C.mixc(s.ink, tone('night'), 0.3))
    walls = ('soft', 'secondary', 'accent', 'primary', 'muted', 'paper')
    for i in range(N):
        x, y, w, h = A[f'tile{i}']
        r = C.rnd(30 + i)
        wall = C.mixc(s.col(walls[i]), s.paper, 0.45)
        with C.clip(ctx, lambda x=x, y=y, w=w, h=h: C.rrect(ctx, x, y, w, h, 16)):
            C.rect(ctx, x, y, w, h, wall)
            kind = i % 3
            if kind == 0:                                     # a bookshelf
                for k in range(2):
                    sy = y + h * (0.25 + k * 0.22)
                    C.rect(ctx, x + w * 0.05, sy, w * 0.3, 8, C.shade(wall, -0.3))
                    bx = x + w * 0.06
                    for b in range(5):
                        bw, bh = r.uniform(10, 18), r.uniform(h * 0.08, h * 0.14)
                        C.rect(ctx, bx, sy - bh, bw, bh, s.col(walls[(b + i) % 6]), 2)
                        bx += bw + 3
            elif kind == 1:                                   # a window with a moving cloud
                wx, wy, ww, wh = x + w * 0.62, y + h * 0.12, w * 0.3, h * 0.38
                C.rect(ctx, wx, wy, ww, wh, tone('sky'), 6)
                cx = wx + ((t * 8 + i * 40) % (ww + 80)) - 40
                with C.clip(ctx, lambda: ctx.rectangle(wx, wy, ww, wh)):
                    C.circle(ctx, cx, wy + wh * 0.35, wh * 0.12, C.alpha(s.paper, 0.9))
                    C.circle(ctx, cx + wh * 0.12, wy + wh * 0.32, wh * 0.15, C.alpha(s.paper, 0.9))
                C.rect(ctx, wx + ww / 2 - 3, wy, 6, wh, C.shade(wall, -0.3))
            else:                                             # a poster and a plant
                C.rect(ctx, x + w * 0.1, y + h * 0.14, w * 0.2, h * 0.3, C.mixc(s.col(walls[(i + 2) % 6]), s.ink, 0.15), 4)
                with C.at(ctx, x + w * 0.85, y + h * 0.95, rot=0.04 * C.wob(t, 0.2, i)):
                    for a in (-0.6, 0, 0.6):
                        C.oval(ctx, h * 0.12 * math.sin(a), -h * 0.3 - h * 0.08 * math.cos(a), h * 0.04, h * 0.12)
                        C.fill(ctx, tone('plant'))
                    C.rect(ctx, -h * 0.06, -h * 0.16, h * 0.12, h * 0.16, s.primary, 3)
            # a little lamp light that breathes
            C.circle(ctx, x + w * 0.5, y + h * 0.05, w * 0.35, C.alpha(s.paper, 0.06 + 0.03 * C.wob(t, 0.25, i)))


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
        C.rect(ctx, px + w * 0.06, py - h * 0.008, w * 0.16, h * 0.016, C.alpha(s.paper, 0.7), 3)
        C.circle(ctx, px + w * 0.03, py, h * 0.022, C.mixc(tone('ok'), tone('alarm'), muted))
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
        C.rect(ctx, cx - bh * 0.1, by + bh / 2 - bh * 0.1, bh * 0.2, bh * 0.2, C.alpha(s.ink, 0.6), 3)
