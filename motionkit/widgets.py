"""Things promos are made of: app windows, chat rows, toasts, stat cards, charts, badges. All drawn in the look,
all laid out by containers (text is centred, fitted and padded by code), all logged for the safe check.

Each takes a position and a size and an optional 0..1 `k` for how far it has arrived or grown.
"""
import math
from . import core as C
from . import look


def S():
    """the current brand"""
    return look.S()


def commas(n):
    """12345 as '12,345'"""
    return f'{int(round(n)):,}'


def window(ctx, x, y, w, h, title='', fill='paper', bar='soft', tag='window'):
    """an app window: a title bar with three dots, and a body. Returns the body box (x, y, w, h)."""
    s = S()
    r = s.radius
    bh = 64
    look.card(ctx, x, y, w, h, fill, r, tag)
    with C.clip(ctx, lambda: C.rrect(ctx, x, y, w, h, r)):
        C.rect(ctx, x, y, w, bh, s.col(bar))
    lw = look.line_w(ctx)
    C.rect(ctx, x, y + bh - lw / 2, w, lw, s.ink)
    look.ink(ctx, lambda: C.rrect(ctx, x, y, w, h, r))
    for i, c in enumerate(('primary', 'accent', 'secondary')):
        look.block(ctx, lambda i=i: ctx.arc(x + 40 + i * 34, y + bh / 2, 10, 0, C.TAU), c, shadow=False, lw=4)
    if title:
        C.text_box(ctx, title, x + 150, y, w - 300, bh, 22, s.ink, 'text')
    return x, y + bh, w, h - bh


def chat_row(ctx, x, y, w, name, msg, color='secondary', k=1.0, avatar=None, h=104, faded=False, tag=None):
    """one message in a channel: avatar, name, text. k: 0..1 arrival (slides up and fades in)."""
    s = S()
    def body():
        with C.at(ctx, 0, (1 - C.out_cubic(k)) * 30):
            ar = h * 0.36
            ax, ay = x + ar + 8, y + h / 2
            if avatar:
                avatar(ctx, ax, ay, ar)
            else:
                look.block(ctx, lambda: ctx.arc(ax, ay, ar, 0, C.TAU), color, shadow=False)
            tx = x + ar * 2 + 34
            C.text(ctx, name, tx, y + h * 0.36, h * 0.2, s.col('muted') if faded else s.ink, 'text', 'l')
            size = C.fit_size(msg, w - (tx - x) - 16, h * 0.24, 'text-medium')
            C.text(ctx, msg, tx, y + h * 0.36 + h * 0.2 + size + 8, size, s.col('muted') if faded else s.ink, 'text-medium', 'l')
            C.log_box(ctx, x, y, w, h, tag or name)
    C.group(ctx, body, min(1.0, k * 2.5))


def toast(ctx, msg, cx, cy, size=30, fill='ink', col='paper', icon=None, k=1.0, tag=None):
    """a notification pill. icon: a colour name for a status dot on the left."""
    s = S()
    w, h = C.pill_size(msg, size, 'text')
    w += h * 0.7 if icon else 0
    def body():
        with C.at(ctx, cx, cy - (1 - C.out_back(k)) * 60, scale=0.85 + 0.15 * C.out_back(k)):
            look.block(ctx, lambda: C.rrect(ctx, -w / 2, -h / 2, w, h, h / 2), fill)
            C.log_box(ctx, -w / 2, -h / 2, w, h, tag or msg)
            off = 0
            if icon:
                C.circle(ctx, -w / 2 + h * 0.55, 0, h * 0.2, s.col(icon)); off = h * 0.5
            C.text_box(ctx, msg, -w / 2 + off, -h / 2, w - off, h, size, s.col(col), 'text')
    C.group(ctx, body, min(1.0, k * 3))
    return w, h


def stat(ctx, x, y, w, h, label, value, fill='paper', value_col='ink', tag=None):
    """a number card: a small label on top, a big value under it"""
    s = S()
    look.card(ctx, x, y, w, h, fill, tag=tag or label)
    C.text_box(ctx, label.upper(), x, y + h * 0.06, w, h * 0.3, h * 0.11, s.col('muted') if fill == 'paper' else s.ink, 'text')
    C.text_box(ctx, value, x, y + h * 0.3, w, h * 0.64, h * 0.36, s.col(value_col), 'display')


def bars(ctx, x, y, w, h, values, k=1.0, colors=('secondary',), labels=None, vmax=None, gap=0.3, tag='chart'):
    """a bar chart that grows from the baseline with k (0..1). values: numbers; labels: text under each bar."""
    s = S()
    n = len(values)
    vmax = vmax or max(values) or 1
    bw = w / (n + (n - 1) * gap)
    lab_h = 44 if labels else 0
    base = y + h - lab_h
    C.log_box(ctx, x, y, w, h, tag)
    for i, v in enumerate(values):
        bx = x + i * bw * (1 + gap)
        bh = max(6.0, (h - lab_h) * v / vmax * C.out_cubic(C.lin(k, i * 0.08, 0.6 + i * 0.08)))
        look.block(ctx, lambda bx=bx, bh=bh: C.rrect(ctx, bx, base - bh, bw, bh, min(12, bw / 4)), colors[i % len(colors)], shadow_k=0.6)
        if labels:
            C.text_box(ctx, labels[i], bx - bw * gap / 2, base + 6, bw * (1 + gap), lab_h - 6, 20, s.ink, 'text')
    C.rect(ctx, x - 10, base - 3, w + 20, 6, s.ink, 3)


def progress(ctx, x, y, w, h, k, fill='secondary', back='paper', tag='progress'):
    """a progress bar, k = 0..1 full"""
    look.card(ctx, x, y, w, h, back, h / 2, tag)
    if k > 0.01:
        with C.clip(ctx, lambda: C.rrect(ctx, x, y, w, h, h / 2)):
            C.rect(ctx, x, y, w * C.clamp(k), h, S().col(fill))
        look.ink(ctx, lambda: C.rrect(ctx, x, y, w, h, h / 2))


def badge(ctx, cx, cy, r, line1, line2=None, fill='accent', ribbon='primary', rot=0.0, tag='badge'):
    """a rosette: a scalloped medal with two ribbon tails and a label"""
    s = S()
    with C.at(ctx, cx, cy, rot=rot):
        for side in (-1, 1):
            look.block(ctx, lambda side=side: C.poly(ctx, [(side * r * 0.15, r * 0.5), (side * r * 0.75, r * 0.5), (side * r * 0.95, r * 1.75),
                                                           (side * r * 0.55, r * 1.45), (side * r * 0.25, r * 1.8)]), ribbon)
        def scallop():
            n = 14
            for i in range(n):
                a = i * C.TAU / n
                ctx.new_sub_path(); ctx.arc(r * 0.86 * math.cos(a), r * 0.86 * math.sin(a), r * 0.24, 0, C.TAU)
            ctx.new_sub_path(); ctx.arc(0, 0, r * 0.9, 0, C.TAU)
        look.block(ctx, scallop, fill, outline=False)
        look.block(ctx, lambda: ctx.arc(0, 0, r * 0.74, 0, C.TAU), 'paper', shadow=False)
        C.log_box(ctx, -r * 1.1, -r * 1.1, r * 2.2, r * 2.9, tag)
        if line2:
            C.text_box(ctx, line1, -r * 0.62, -r * 0.42, r * 1.24, r * 0.42, r * 0.2, s.col('muted'), 'text')
            C.text_box(ctx, line2, -r * 0.66, -r * 0.08, r * 1.32, r * 0.52, r * 0.34, s.ink, 'display')
        else:
            C.text_box(ctx, line1, -r * 0.66, -r * 0.3, r * 1.32, r * 0.6, r * 0.36, s.ink, 'display')


def cursor(ctx, x, y, s=1.0, click=0.0):
    """a pointer arrow. click 0..1 squeezes it and draws a ring."""
    if click > 0.02:
        look.ink(ctx, lambda: ctx.arc(x, y, 18 + 30 * click, 0, C.TAU), lw=5, col=C.alpha(S().ink, 1 - click))
    with C.at(ctx, x, y, scale=s * (1 - 0.12 * math.sin(math.pi * C.clamp(click)))):
        look.block(ctx, lambda: C.poly(ctx, [(0, 0), (0, 62), (17, 47), (29, 74), (41, 68), (29, 42), (50, 40)]), 'paper', lw=5)


def stars(ctx, cx, cy, r, n=5, k=5.0, fill='accent', gap=0.35):
    """a row of n stars, the first k of them filled (k may be fractional: the next one is growing)"""
    total = n * 2 * r + (n - 1) * r * gap
    for i in range(n):
        x = cx - total / 2 + r + i * (2 * r + r * gap)
        a = C.clamp(k - i)
        if a > 0.01:
            sc = C.out_back(a)
            with C.at(ctx, x, cy, scale=sc, rot=(1 - a) * -0.6):
                look.block(ctx, lambda: C.star_path(ctx, 0, 0, r, r * 0.5), fill, shadow_k=0.6)
    C.log_box(ctx, cx - total / 2, cy - r, total, 2 * r, 'stars')


def mug(ctx, x, y, h, fill='paper', t=0.0, steam=0.0, saucer=False, coffee=None, flip=False, tag=None):
    """a mug standing ON (x, y): y is the surface it sits on (a table's top), h its height. In draw order, back to
    front: the saucer (wider than the mug, flat under its foot), the handle (a ring on the side, its ends hidden by
    the body), the body, the coffee in the rim, the steam. flip=True puts the handle on the left; saucer may name its colour."""
    s = S()
    w = h * 0.82
    side = -1 if flip else 1
    if saucer:                                           # under the mug: drawn first, its top level with the foot
        sc = s.col(saucer) if isinstance(saucer, str) else C.shade(s.col(fill), 0.08)
        look.block(ctx, lambda: C.oval(ctx, x, y - h * 0.04, w * 0.78, h * 0.08), sc, shadow_k=0.5)
        look.block(ctx, lambda: C.oval(ctx, x, y - h * 0.06, w * 0.44, h * 0.035), C.shade(sc, 0.12), shadow=False, outline=False)
        y -= h * 0.05                                    # the mug stands on the saucer
    hx, hy, hr = x + side * w * 0.5, y - h * 0.5, h * 0.24
    ctx.new_path(); ctx.arc(hx, hy, hr, 0, C.TAU)        # the handle: a thick ring, half of it inside the body
    C.stroke(ctx, s.col(fill), h * 0.11)
    ctx.new_path(); ctx.arc(hx, hy, hr, 0, C.TAU)
    look.ink(ctx, lambda: (ctx.new_sub_path(), ctx.arc(hx, hy, hr + h * 0.055, 0, C.TAU), ctx.new_sub_path(),
                           ctx.arc(hx, hy, hr - h * 0.055, 0, C.TAU)), lw=max(1.5, h * 0.012))
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - h, w, h, h * 0.12), fill)
    coffee = s.col(coffee) if coffee is not None else C.mixc(s.ink, s.col(fill), 0.25)
    look.block(ctx, lambda: C.oval(ctx, x, y - h + h * 0.05, w * 0.42, h * 0.04), coffee, shadow=False, outline=False)
    if steam > 0:
        for k in range(3):
            ph = (t * 0.5 + k / 3) % 1
            a = 0.55 * steam * math.sin(math.pi * ph)
            sx = x - w * 0.25 + k * w * 0.25
            C.line(ctx, [(sx + h * 0.06 * math.sin(t * 1.3 + k + j * 0.7), y - h * 1.08 - ph * h * 0.5 - j * h * 0.09)
                         for j in range(5)], C.alpha(s.paper, a), max(3, h * 0.04))
    C.log_box(ctx, x - w / 2 - (w * 0.3 if saucer else 0), y - h, w * (1.6 if saucer else 1.3), h, tag or 'mug')


def ticker(ctx, value, x, y, size, k=1.0, prev=None, fill='ink', fname='display', align='c', commas_=True, tag='ticker'):
    """A counter whose digits roll to the new value: fixed-width digit slots, each digit that changes slides up out of
    its slot as the new one slides in (k 0..1 eases the roll). value / prev: the numbers after and before; x, y: the
    anchor (align 'c', 'l' or 'r'), y the baseline; size the cap height. A number never changes in one frame."""
    s = S()
    col = s.col(fill)
    new = commas(value) if commas_ else str(int(round(value)))
    old = (commas(prev) if commas_ else str(int(round(prev)))) if prev is not None else new
    width = max(len(new), len(old))
    new, old = new.rjust(width), old.rjust(width)
    dw = max(C.text_w(d, size, fname) for d in '0123456789')
    cw = C.text_w(',', size, fname)
    slots = [cw if ch == ',' else dw for ch in (new if k >= 0.5 else old)]
    total = sum(slots)
    x0 = x - total / 2 if align == 'c' else x if align == 'l' else x - total
    e = C.inout(C.clamp(k))
    h = size * 1.45                                       # a digit travels out of its window, which is one digit tall
    with C.clip(ctx, lambda: ctx.rectangle(x0 - 4, y - size * 1.18, total + 8, size * 1.36)):
        cx = x0
        for i, (a, b) in enumerate(zip(old, new)):
            w = slots[i]
            if a == b:
                if b.strip():
                    C.text(ctx, b, cx + w / 2, y, size, col, fname, 'c')
            else:
                ee = C.clamp(e * 1.15 - 0.15 * (width - 1 - i) / max(1, width))    # the last digits roll first
                if a.strip() and ee < 1:
                    C.text(ctx, a, cx + w / 2, y - h * ee, size, C.alpha(col, 1 - ee), fname, 'c')
                if b.strip() and ee > 0:
                    C.text(ctx, b, cx + w / 2, y + h * (1 - ee), size, C.alpha(col, ee), fname, 'c')
            cx += w
    C.log_box(ctx, x0, y - size, total, size, tag)


def anchor(ctx, x, y):
    """where the point (x, y) of the thing being drawn now is on the screen (camera included): pass it to connector()"""
    px, py = ctx.user_to_device(x, y)
    return px / C.RS, py / C.RS


def connector(ctx, a, b, k=1.0, bend=0.18, col='ink', lw=6, head=26, gap=14, dash=None):
    """An arrow from anchor a to anchor b (screen points from anchor(), so it stays attached while either thing
    moves), drawn on along its length as k goes 0..1, curved by `bend` (a share of its length, + bows left), with
    a head that lands at the end. gap: px kept clear at both ends, so it touches neither shape"""
    (x0, y0), (x1, y1) = a, b
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 2 * gap + 1 or k <= 0:
        return
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    x0, y0, x1, y1 = x0 + ux * gap, y0 + uy * gap, x1 - ux * gap, y1 - uy * gap
    mx, my = (x0 + x1) / 2 - uy * bend * L, (y0 + y1) / 2 + ux * bend * L

    def pt(u):
        return ((1 - u) ** 2 * x0 + 2 * (1 - u) * u * mx + u * u * x1, (1 - u) ** 2 * y0 + 2 * (1 - u) * u * my + u * u * y1)

    e = C.clamp(k)
    ctx.save(); ctx.identity_matrix(); ctx.scale(C.RS, C.RS)
    c = S().col(col)
    steps = max(2, int(40 * e))
    pts = [pt(e * i / steps) for i in range(steps + 1)]
    ctx.new_path(); ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    if dash:
        ctx.set_dash(dash)
    C.stroke(ctx, c, lw)
    ctx.set_dash([])
    if head and e > 0.05:
        (ax, ay), (bx, by) = pt(max(0.0, e - 0.02)), pt(e)
        ang = math.atan2(by - ay, bx - ax)
        hs = head * C.smooth(C.clamp((e - 0.05) / 0.25))
        ctx.new_path(); ctx.move_to(bx + math.cos(ang) * hs * 0.35, by + math.sin(ang) * hs * 0.35)
        for da in (2.5, -2.5):
            ctx.line_to(bx + math.cos(ang + da) * hs, by + math.sin(ang + da) * hs)
        ctx.close_path(); C.fill(ctx, c)
    ctx.restore()
    return pt(e)
