"""Split screen: two halves with a slanted seam, for expectation and reality, before and after, us and them.

The film draws each side's content with `with clip_left(ctx, dial):` and `with clip_right(ctx, dial):`. dial moves
the seam: 0.5 shares the screen, 0 gives the first side most of it, 1 the second (reality wins). On a phone screen the seam runs
across (top and bottom). Anchors: left (box of the first side's middle), right, seam (its middle point), and
tag_left / tag_right (where a short label sits, on the side's own colour).
"""
import math
from motionkit import core as C, look
from motionkit.scenes import fit, landscape

SLANT = 0.08                    # how far the seam leans, as a share of the screen


def _seam(dial):
    """the seam's middle as a share of the screen width (landscape) or height (vertical)"""
    return C.mix(0.8, 0.2, C.clamp(dial))


def _path(ctx, dial, side):
    """the outline of one side: left (-1) or right (1); top and bottom when the screen is vertical"""
    W, H = C.W, C.H
    m = _seam(dial)
    big = 400
    if landscape():
        a, b = (m + SLANT / 2) * W, (m - SLANT / 2) * W
        pts = [(-big, -big), (a + (b - a) * (-big / H), -big), (a + (b - a) * ((H + big) / H), H + big), (-big, H + big)] if side < 0 else \
              [(a + (b - a) * (-big / H), -big), (W + big, -big), (W + big, H + big), (a + (b - a) * ((H + big) / H), H + big)]
    else:
        a, b = (m - SLANT / 2) * H, (m + SLANT / 2) * H
        ya, yb = a + (b - a) * (-big / W), a + (b - a) * ((W + big) / W)
        pts = [(-big, -big), (W + big, -big), (W + big, yb), (-big, ya)] if side < 0 else \
              [(-big, ya), (W + big, yb), (W + big, H + big), (-big, H + big)]
    C.poly(ctx, pts)


class _Clip:
    def __init__(self, ctx, dial, side):
        self.ctx, self.dial, self.side = ctx, dial, side

    def __enter__(self):
        self.ctx.save(); self.ctx.new_path(); _path(self.ctx, self.dial, self.side); self.ctx.clip()
        return self

    def __exit__(self, *a):
        self.ctx.restore()


def clip_left(ctx, dial=0.5):
    """draw only on the first side (left, or top on a vertical screen): `with clip_left(ctx, dial): ...`"""
    return _Clip(ctx, dial, -1)


def clip_right(ctx, dial=0.5):
    """draw only on the second side (right, or bottom on a vertical screen)"""
    return _Clip(ctx, dial, 1)


def layout(dial=0.5):
    """anchors for this screen size and seam position"""
    W, H = C.W, C.H
    m = _seam(dial)
    if landscape():
        return {'left': (0, 0, m * W, H), 'right': (m * W, 0, (1 - m) * W, H), 'seam': (m * W, H / 2),
                'tag_left': (m * W * 0.5, H * 0.12), 'tag_right': (m * W + (1 - m) * W * 0.5, H * 0.12)}
    return {'left': (0, 0, W, m * H), 'right': (0, m * H, W, (1 - m) * H), 'seam': (W / 2, m * H),
            'tag_left': (W / 2, m * H * 0.12), 'tag_right': (W / 2, m * H + (1 - m) * H * 0.9)}


def framings():
    """camera keys: wide (both sides), close (the first side), insert (the second side)"""
    A = layout()
    lx, ly, lw, lh = A['left']
    rx, ry, rw, rh = A['right']
    return {'wide': (1.0, C.W / 2, C.H / 2), 'close': fit(1.3, lx + lw * 0.55, ly + lh / 2), 'insert': fit(1.3, rx + rw * 0.45, ry + rh / 2)}


def _side(ctx, t, dial, side):
    """one side's backdrop: its colour and a texture that drifts the other way from the other side's"""
    s = look.S()
    col = s.col('soft' if side < 0 else 'accent')
    with C.bleed():
        C.rect(ctx, -400, -400, C.W + 800, C.H + 800, col)
        step = 64
        off = (t * 22 * side) % step
        ctx.new_path()
        for j in range(-6, int(C.H / step) + 8):
            for i in range(-6, int(C.W / step) + 8):
                if (i + j) % 2 == 0:
                    ctx.new_sub_path(); ctx.arc(i * step + off, j * step + off * 0.5, 4 if side < 0 else 6, 0, C.TAU)
        C.fill(ctx, C.mixc(col, s.ink, 0.12))


def back(ctx, t, dial=0.5, **o):
    """both sides' backdrops; the film then draws into each side with clip_left and clip_right"""
    _side(ctx, t, dial, 1)                  # the second side under the whole screen, the first clipped over it:
    with _Clip(ctx, dial, -1):              # two clipped halves would leave a hairline of bare canvas at the seam
        _side(ctx, t, dial, -1)


def front(ctx, t, dial=0.5, **o):
    """the seam itself: an ink band with a light edge that shivers a little"""
    s = look.S()
    W, H = C.W, C.H
    m = _seam(dial)
    lw = 14
    with C.bleed():
        if landscape():
            a, b = (m + SLANT / 2) * W, (m - SLANT / 2) * W
            p = [(a + (b - a) * (-0.2), -0.2 * H), (a + (b - a) * 1.2, 1.2 * H)]
        else:
            a, b = (m - SLANT / 2) * H, (m + SLANT / 2) * H
            p = [(-0.2 * W, a - (b - a) * 0.2), (1.2 * W, b + (b - a) * 0.2)]
        C.line(ctx, p, s.ink, lw + 2 * math.sin(t * 2.3))
        d = (6, 0) if landscape() else (0, 6)
        C.line(ctx, [(x + d[0], y + d[1]) for x, y in p], C.alpha(s.paper, 0.6), 3)
