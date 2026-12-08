"""Small drawing helpers this film uses on top of the kit: filled shapes that take their colour, containers made to
fit their text, moving backgrounds, a word that slams in, and the steady layer.

This film is picture-led and has no outlines, so it draws with these instead of the kit's look.py (which gives every
shape the brand's outline and hard shadow). Sizes of type are cap heights, as everywhere in the kit.
"""
import math, random
import cairo
from motionkit.core import *
from motionkit.look import burst            # sunburst rays: burst(ctx, x, y, r0, r1, n, col, rot, width)


# ---------- shapes that take their colour ----------
def fill_rrect(ctx, x, y, w, h, r, col):
    """a filled rounded rectangle"""
    ctx.new_path(); rrect(ctx, x, y, w, h, r); src(ctx, col); ctx.fill()


def ellipse(ctx, x, y, rx, ry, col, rot=0.0):
    """a filled ellipse, turned by rot"""
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(max(rx, 1e-3), max(ry, 1e-3))
    ctx.new_path(); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore(); src(ctx, col); ctx.fill()


def star(ctx, x, y, r_out, r_in, col, n=5, rot=-math.pi / 2):
    """a filled star with n points"""
    ctx.new_path(); star_path(ctx, x, y, r_out, r_in, n, rot); src(ctx, col); ctx.fill()


def sparkle(ctx, x, y, r, col, rot=0.0):
    """a four-point glint"""
    star(ctx, x, y, r, r * 0.22, col, 4, rot)


def rgrad(x, y, r, stops):
    """a radial gradient from (offset, colour) stops, for ctx.set_source"""
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    for o, c in stops:
        g.add_color_stop_rgba(o, *c)
    return g


# ---------- containers made to fit their text ----------
def pill_wh(s, size, fname='text', padx=0.75, pady=0.6):
    """(w, h) of a container that holds one line with padding (in cap heights)"""
    return text_w(s, size, fname) + 2 * padx * size, size * (1 + 2 * pady)


def pill(ctx, s, cx, cy, size, fill, bg, fname='text', padx=0.75, pady=0.6, r=None, align='c', max_w=None):
    """a rounded box around one line, the text centred in it. cx, cy = the box's centre (align c), its left-middle
    (align l) or its right-middle (align r). Returns (x, y, w, h)."""
    if max_w:
        w0, _ = pill_wh(s, size, fname, padx, pady)
        if w0 > max_w:
            size *= max_w / w0
    w, h = pill_wh(s, size, fname, padx, pady)
    x = cx - w / 2 if align == 'c' else cx if align == 'l' else cx - w
    y = cy - h / 2
    log_box(ctx, x, y, w, h, 'pill')
    fill_rrect(ctx, x, y, w, h, h / 2 if r is None else r, bg)
    text(ctx, s, x + w / 2, cy + size / 2, size, fill, fname, 'c')
    return x, y, w, h


def drop(ctx, x, y, w, h, r, a=0.22, off=14):
    """a soft drop shadow under a card: three widening rounded boxes"""
    for i, k in enumerate((1.0, 0.6, 0.3)):
        g = 6 + i * 8
        fill_rrect(ctx, x - g / 2, y + off - g / 2 + 4, w + g, h + g, r + g / 2, (0, 0, 0, a * k / 2))


def card(ctx, x, y, w, h, col, r=26, shadow=True):
    """a rounded panel with a soft drop shadow. It logs itself for the safe check"""
    if shadow:
        drop(ctx, x, y, w, h, r, 0.2, 10)
    log_box(ctx, x, y, w, h, 'card')
    fill_rrect(ctx, x, y, w, h, r, col)


def bubble(ctx, x, y, s, side, col, txt, size=34, max_w=640, fname='text', k=1.0, typed=None):
    """a speech bubble anchored at the tip of its tail (x, y = bottom left for side 'l', bottom right for 'r'),
    sized to its text with even padding. k 0..1 scales it in from the tail. typed: how many characters have been
    said so far; those are solid and the rest faint, so the bubble holds its whole text from its first frame.
    Returns (w, h)."""
    padx, pady, lh = 0.7 * size, 0.65 * size, 1.6
    lines = wrap(s, max_w - 2 * padx, size, fname)
    w = max(text_w(l, size, fname) for l in lines) + 2 * padx
    h = (len(lines) - 1) * lh * size + size + 2 * pady
    if k <= 0.001:
        return w, h
    ctx.save()
    ctx.translate(x, y); ctx.scale(max(k, 1e-3), max(k, 1e-3))
    bx = 0 if side == 'l' else -w
    r = min(size * 0.8, h / 2)
    drop(ctx, bx, -h, w, h, r, 0.16, 8)
    log_box(ctx, bx, -h, w, h, 'bubble')
    fill_rrect(ctx, bx, -h, w, h, r, col)
    d = 1 if side == 'l' else -1
    ctx.new_path(); ctx.move_to(0, -size * 0.9); ctx.line_to(-d * size * 0.45, 0); ctx.line_to(d * size * 0.9, -size * 0.2)
    ctx.close_path(); src(ctx, col); ctx.fill()
    n = typed if typed is not None else 10 ** 6
    for i, l in enumerate(lines):
        shown = l[:max(0, n)]; n -= len(l) + 1
        if len(shown) < len(l):
            text(ctx, l, bx + padx, -h + pady + i * lh * size + size, size, alpha(txt, 0.26), fname, 'l')
        if shown:
            text(ctx, shown, bx + padx, -h + pady + i * lh * size + size, size, txt, fname, 'l')
    ctx.restore()
    return w, h


TICK, UNTICKED, BAR = hexc('22C55E'), hexc('E6E8F0'), hexc('2F6BFF')


def checkbox(ctx, x, y, s, k, col=TICK, off=UNTICKED):
    """a box that fills with col and draws its tick as k goes 0..1"""
    fill_rrect(ctx, x - s / 2, y - s / 2, s, s, s * 0.22, mixc(off, col, clamp(k * 3)))
    if k > 0:
        ctx.new_path(); ctx.set_line_width(s * 0.14); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        p = [(x - s * 0.25, y), (x - s * 0.06, y + s * 0.2), (x + s * 0.27, y - s * 0.22)]
        kk = clamp(k)
        ctx.move_to(*p[0])
        if kk < 0.4:
            q = kk / 0.4; ctx.line_to(p[0][0] + (p[1][0] - p[0][0]) * q, p[0][1] + (p[1][1] - p[0][1]) * q)
        else:
            ctx.line_to(*p[1]); q = (kk - 0.4) / 0.6; ctx.line_to(p[1][0] + (p[2][0] - p[1][0]) * q, p[1][1] + (p[2][1] - p[1][1]) * q)
        src(ctx, WHITE); ctx.stroke()


def progress(ctx, x, y, w, h, k, col=BAR, bg=UNTICKED):
    """a progress bar, k = 0..1 full"""
    fill_rrect(ctx, x, y, w, h, h / 2, bg)
    if k > 0:
        fill_rrect(ctx, x, y, max(h, w * clamp(k)), h, h / 2, col)


# ---------- backgrounds that move ----------
def grad_bg(ctx, c0, c1, ang=0.0):
    """backdrop: a two-colour gradient over the whole frame"""
    ctx.set_source(lgrad(W / 2 - math.sin(ang) * W / 2, 0, W / 2 + math.sin(ang) * W / 2, H, [(0, c0), (1, c1)])); ctx.paint()


def dots_bg(ctx, t, col, spacing=48, r=6, drift=(30, -18), pulse=0.0):
    """backdrop: a field of dots that drifts"""
    ox, oy = (t * drift[0]) % spacing, (t * drift[1]) % spacing
    for j in range(-1, int(H / spacing) + 2):
        for i in range(-1, int(W / spacing) + 2):
            x = i * spacing + ox + (spacing / 2 if j % 2 else 0); y = j * spacing + oy
            rr = r * (1 + 0.6 * pulse) * (0.7 + 0.3 * math.sin(x * 0.006 + y * 0.004 - t * 2.2))
            circle(ctx, x, y, rr, col)


def stripes_bg(ctx, t, col, width=70, ang=-0.5, speed=60):
    """backdrop: diagonal stripes that slide"""
    ctx.save(); ctx.translate(W / 2, H / 2); ctx.rotate(ang)
    off = (t * speed) % (width * 2)
    for i in range(-30, 30):
        ctx.rectangle(i * width * 2 + off, -H * 1.5, width, H * 3)
    src(ctx, col); ctx.fill(); ctx.restore()


def sparkles(ctx, t, seed, n, col, area=(0, 0, W, H), size=22):
    """glints that twinkle in an area, each in its own rhythm"""
    rng = random.Random(seed)
    for i in range(n):
        x = area[0] + rng.random() * area[2]; y = area[1] + rng.random() * area[3]
        ph = rng.random() * 6.28; sp = rng.uniform(1.5, 3.5)
        k = max(0.0, math.sin(t * sp + ph))
        if k > 0.05:
            sparkle(ctx, x, y, size * k, alpha(col, k), t * 0.5 + i)


def confetti(ctx, t, t0, n, seed, x0, y0, spread, power, cols, life=3.2):
    """paper thrown up from x0, y0 at t0: it flies, tumbles and falls out of the picture"""
    d = t - t0
    if d < 0 or d > life:
        return
    rng = random.Random(seed)
    fade = 1 - lin(d, life - 0.6, life)
    for i in range(n):
        a = rng.uniform(-math.pi * 0.95, -math.pi * 0.05) if spread < 2 else rng.uniform(0, 2 * math.pi)
        v = rng.uniform(700, 1700) * power
        wobble, spin = rng.uniform(2, 5), rng.uniform(-9, 9)
        w, h = rng.uniform(12, 24), rng.uniform(7, 14)
        tumble = rng.uniform(4, 10)
        vx, vy = math.cos(a) * v * spread, math.sin(a) * v
        k = (1 - math.exp(-1.6 * d)) / 1.6
        x = x0 + vx * k + 40 * math.sin(d * wobble + i)
        y = y0 + vy * k + 0.5 * 900 * d * d * 0.55
        if y > H + 60:
            continue
        ctx.save(); ctx.translate(x, y); ctx.rotate(d * spin + i); ctx.scale(1, max(0.15, abs(math.cos(d * tumble + i))))
        c = cols[i % len(cols)]
        if i % 5 == 0:
            star(ctx, 0, 0, w * 0.7, w * 0.32, alpha(c, fade))
        else:
            fill_rrect(ctx, -w / 2, -h / 2, w, h, 3, alpha(c, fade))
        ctx.restore()


def rings(ctx, t, t0, x, y, col, n=3, speed=900, width=14, life=0.8):
    """rings that spread from a point after t0 and fade: the mark of an impact"""
    d = t - t0
    if d < 0 or d > life + 0.3:
        return
    for i in range(n):
        dd = d - i * 0.08
        if dd <= 0:
            continue
        a = 1 - lin(dd, 0, life)
        if a > 0:
            ctx.new_path(); ctx.arc(x, y, dd * speed, 0, 2 * math.pi); ctx.set_line_width(width * a + 1); src(ctx, alpha(col, a)); ctx.stroke()


# ---------- type that lands ----------
def slab_text(ctx, s, x, y, size, fill, slab=None, fname='display', dx=10, dy=14, n=10):
    """one line (y = baseline) standing on a stacked slab of colour `slab` that runs dx, dy down to the right"""
    if slab:
        for i in range(n, 0, -1):
            ctx.new_path(); text_path(ctx, s, x + dx * i / n, y + dy * i / n, size, fname)
            src(ctx, slab); ctx.fill()
    text(ctx, s, x, y, size, fill, fname)


def slam(ctx, word, x, y, size, t, hit, fill, slab=None, fname='display', dur=0.32, depth=18, rot0=-0.18, out_t=None,
         out_dur=0.3, max_w=1500):
    """a word that drops from big to its size and lands on `hit`, on a slab `depth` px deep"""
    size = fit_size(word, max_w, size, fname)
    k = lin(t, hit - dur, hit)
    if k <= 0:
        return
    a = 1.0
    if out_t is not None:
        a = 1 - lin(t, out_t, out_t + out_dur)
        if a <= 0:
            return
    e = out_cubic(k)
    sc = mix(2.6, 1.0, e) + 0.06 * spring(t, hit, 3.0, 6.0)

    def draw():
        ctx.save(); ctx.translate(x, y); ctx.rotate(mix(rot0, 0, e)); ctx.scale(max(sc, 1e-3), max(sc, 1e-3))
        slab_text(ctx, word, 0, size / 2, size, fill, slab, fname, depth * 0.7, depth)
        ctx.restore()
    group(ctx, draw, a * min(1, k * 2.5))


def stretch(ctx, word, x, y, size, t, t0, t1, fill, fname='display', max_sx=1.6, slab=None, max_w=1500):
    """a held note: the word widens over [t0, t1] and springs back after"""
    max_sx = min(max_sx, max(1.0, max_w / max(1, text_w(word, size, fname))))
    size = fit_size(word, max_w / max_sx, size, fname)
    sx = mix(1.0, max_sx, smooth(lin(t, t0, t1))) + 0.15 * spring(t, t1, 2.5, 5)
    ctx.save(); ctx.translate(x, y); ctx.scale(sx, 1 / math.sqrt(sx))
    slab_text(ctx, word, 0, size / 2, size, fill, slab, fname, 10, 14, 8)
    ctx.restore()


# ---------- the steady layer ----------
# A shot queues what must not move with the camera (a counter, a caption) with steady(fn); the film's `overlay`
# draws the queue after the shot and empties it.
_STEADY = []


def steady(fn):
    """queue a drawing for the steady layer: it is drawn over the shot and does not shake with it"""
    _STEADY.append(fn)


def draw_steady(ctx):
    """draw the queue and empty it (the film's overlay calls it once a frame)"""
    for f in _STEADY:
        f(ctx)
    _STEADY.clear()
