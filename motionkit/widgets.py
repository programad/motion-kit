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


SEP = ','       # the thousands separator of every number a widget writes: a film in pt-BR or de sets widgets.SEP = '.'


def commas(n):
    """12345 as '12,345' (with SEP between the thousands)"""
    return f'{int(round(n)):,}'.replace(',', SEP)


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
    cw = C.text_w(SEP, size, fname)
    slots = [cw if ch == SEP else dw for ch in (new if k >= 0.5 else old)]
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


def count(ctx, value, t, x, y, size, fill='ink', fname='display', align='c', suffix='', step=0.2, roll=0.12,
          commas_=True, tag='count'):
    """A number that climbs (3% to 100%, 3 to 3.000 requests): value(t) is read every `step` seconds and each new
    reading rolls in over `roll` seconds like ticker(), so it reads between rolls and no digit pops in one frame.
    x, y: the anchor (align 'c', 'l' or 'r') and baseline; suffix ('%', '/s') is set after the number."""
    s = S()
    t0 = math.floor(t / step) * step
    cur, prev = int(round(value(t0))), int(round(value(t0 - step)))
    k = C.clamp((t - t0) / roll)
    new = commas(cur) if commas_ else str(cur)
    old = commas(prev) if commas_ else str(prev)
    dw = max(C.text_w(d, size, fname) for d in '0123456789')
    width = lambda v: sum(C.text_w(SEP, size, fname) if ch == SEP else dw for ch in v)
    nw = C.mix(width(old), width(new), C.smooth(k))     # a new digit widens the number smoothly, never in one frame
    sw = C.text_w(suffix, size, fname) + size * 0.05 if suffix else 0.0
    total = nw + sw
    x0 = x - total / 2 if align == 'c' else x if align == 'l' else x - total
    ticker(ctx, cur, x0 + nw, y, size, k=k, prev=prev, fill=fill, fname=fname, align='r', commas_=commas_, tag=tag)
    if suffix:
        C.text(ctx, suffix, x0 + total, y, size, s.col(fill), fname, 'r')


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


def speedometer(ctx, cx, cy, r, v, unit='KM/H', ticks=('0', '', '', '', ''), value=None, face='screen', needle='primary',
                arc='secondary', red=0.8, plate=None, crack=0.0, glow=1.0, sweep=(210, -30), tag='speedometer'):
    """A round car gauge: a dial with ticks and their numbers, a red zone, a needle at v (0..1; past 1 it presses on
    its end stop), a unit plate under the hub, and the reading in digits. Everything is fitted to the dial:
    the unit plate is sized for the longest unit a film uses, so a flip between units never changes the type size.

    unit    the text on the plate; plate=(old, new, k) flips it like a flap (k 0..1), or k='jam' shows both,
            each in half of the plate
    ticks   the numbers round the dial, first to last (5 to 9 of them, '' for none)
    value   the digits under the hub (a string, already formatted), or None
    crack   0..1 a crack across the glass that grows from the needle's end stop
    sweep   the dial's start and end angles in degrees (counter-clockwise from 3 o'clock)"""
    s = S()
    col = s.col
    a0, a1 = math.radians(sweep[0]), math.radians(sweep[1])
    ang = lambda k: a0 + (a1 - a0) * k
    C.log_box(ctx, cx - r, cy - r, 2 * r, 2 * r, tag)
    # bezel and face
    look.block(ctx, lambda: ctx.arc(cx, cy, r, 0, C.TAU), C.mixc(col('ink'), col('metal') if 'metal' in s.colors else col('muted'), 0.35), shadow=False)
    look.block(ctx, lambda: ctx.arc(cx, cy, r * 0.92, 0, C.TAU), face, shadow=False)
    from . import neon
    # the lit arc up to the needle, the red zone at the end
    vk = C.clamp(v)
    if vk > 0.002:
        neon.line(ctx, lambda: (ctx.new_sub_path(), ctx.arc_negative(cx, cy, r * 0.8, a0, ang(vk))), arc, r * 0.035, glow=1.6, a=glow)
    ctx.new_path(); ctx.arc_negative(cx, cy, r * 0.8, ang(red), a1)
    C.stroke(ctx, C.alpha(col('alarm') if 'alarm' in s.colors else col('primary'), 0.9), r * 0.05, cap_round=False)
    # ticks and numbers
    n = max(2, len(ticks))
    for i in range(4 * (n - 1) + 1):
        k = i / (4 * (n - 1))
        a = ang(k)
        big = i % 4 == 0
        r0, r1 = r * (0.7 if big else 0.75), r * 0.86
        ctx.new_path(); ctx.move_to(cx + math.cos(a) * r0, cy - math.sin(a) * r0)
        ctx.line_to(cx + math.cos(a) * r1, cy - math.sin(a) * r1)
        C.stroke(ctx, C.alpha(col('paper'), 0.9 if big else 0.5), r * (0.022 if big else 0.012))
        if big and ticks[i // 4]:
            tr = r * 0.55
            tx, ty = cx + math.cos(a) * tr, cy - math.sin(a) * tr
            sz = C.fit_size(ticks[i // 4], r * 0.3, r * 0.11, 'display')
            C.text(ctx, ticks[i // 4], tx, ty + sz / 2, sz, col('paper'), 'display', 'c')
    # unit plate: fixed box, text fitted to the longest unit seen
    pw, ph = r * 0.78, r * 0.2
    px, py = cx - pw / 2, cy + r * 0.28
    look.block(ctx, lambda: C.rrect(ctx, px, py, pw, ph, ph * 0.25), C.mixc(col('ink'), col('paper'), 0.08), shadow=False)
    with C.inside(ctx, px, py, pw, ph, 'unit plate'):
        with C.clip(ctx, lambda: ctx.rectangle(px, py, pw, ph)):
            if plate:
                old, new, k = plate
                longest = max((old, new), key=lambda u: C.text_w(u, 1.0, 'display'))
                sz = C.fit_size(longest, pw * 0.88, ph * 0.62, 'display')
                if k == 'jam':                      # stuck half way: each unit squeezed into its half of the plate
                    for u, hx in ((old, px + pw / 4), (new, px + 3 * pw / 4)):
                        z = C.fit_size(u, pw * 0.44, ph * 0.5, 'display')
                        C.text(ctx, u, hx, py + ph * 0.5 + z / 2, z, col('accent'), 'display', 'c')
                    ctx.new_path(); ctx.move_to(cx, py + 3); ctx.line_to(cx, py + ph - 3)
                    C.stroke(ctx, col('ink'), 3)
                else:                               # a flap: the old unit folds shut, the new one opens
                    e = C.inout(C.clamp(k))
                    u, f = (old, 1 - 2 * e) if e < 0.5 else (new, 2 * e - 1)
                    if f > 0.02:
                        with C.at(ctx, cx, py + ph * 0.5, sy=f, sx=1.0):
                            C.text(ctx, u, 0, sz / 2, sz, col('accent'), 'display', 'c')
            else:
                sz = C.fit_size(unit, pw * 0.88, ph * 0.62, 'display')
                C.text(ctx, unit, cx, py + ph * 0.5 + sz / 2, sz, col('accent'), 'display', 'c')
    # the reading
    if value is not None:
        vw, vh = r * 0.9, r * 0.26
        with C.inside(ctx, cx - vw / 2, cy + r * 0.5, vw, vh, 'reading'):
            sz = C.fit_size(value, vw * 0.9, vh * 0.6, 'display')     # room all round (owner, 14 Dec)
            C.text(ctx, value, cx, cy + r * 0.5 + vh * 0.5 + sz / 2, sz, col('paper'), 'display', 'c')
    # needle (a pressed end stop shivers a little)
    over = max(0.0, v - 1.0)
    a = ang(min(v, 1.0)) - over * 0.04
    L = r * 0.78
    tip = (cx + math.cos(a) * L, cy - math.sin(a) * L)
    nx, ny = -math.sin(a), -math.cos(a)
    C.poly(ctx, [(cx + nx * r * 0.04, cy + ny * r * 0.04), tip, (cx - nx * r * 0.04, cy - ny * r * 0.04),
                 (cx - math.cos(a) * r * 0.12, cy + math.sin(a) * r * 0.12)])
    C.fill(ctx, col(needle))
    neon.line(ctx, lambda: (ctx.move_to(cx, cy), ctx.line_to(*tip)), needle, r * 0.012, glow=2.0, a=0.6 * glow)
    C.circle(ctx, cx, cy, r * 0.08, C.mixc(col('ink'), col('paper'), 0.25))
    if crack > 0:
        ex, ey = cx + math.cos(a1) * r * 0.85, cy - math.sin(a1) * r * 0.85
        rr = C.rnd(7)
        for j in range(5):
            pts = [(ex, ey)]
            ang_ = math.pi + j * 0.45 - 0.9 + rr.uniform(-0.2, 0.2)
            L_ = r * 1.5 * crack * rr.uniform(0.5, 1.0)
            for seg in range(4):
                px_, py_ = pts[-1]
                ang_ += rr.uniform(-0.5, 0.5)
                pts.append((px_ + math.cos(ang_) * L_ / 4, py_ + math.sin(ang_) * L_ / 4))
            with C.clip(ctx, lambda: ctx.arc(cx, cy, r * 0.92, 0, C.TAU)):
                ctx.new_path(); ctx.move_to(*pts[0])
                for p in pts[1:]:
                    ctx.line_to(*p)
                C.stroke(ctx, C.alpha(col('paper'), 0.85), max(1.5, r * 0.01))
    # glass glare
    with C.clip(ctx, lambda: ctx.arc(cx, cy, r * 0.92, 0, C.TAU)):
        C.poly(ctx, [(cx - r, cy - r * 0.2), (cx - r * 0.2, cy - r), (cx + r * 0.05, cy - r), (cx - r, cy + r * 0.05)])
        C.fill(ctx, C.alpha(col('paper'), 0.06))
    return tip


def modal(ctx, x, y, w, h, title, yes, no, k=1.0, yes_fill='primary', no_fill='secondary', hover=None, press=0.0,
          fill='screen', edge='secondary', tag='modal'):
    """A dialog box with a question and two buttons side by side (no on the left, yes on the right, as fills say).
    k 0..1 its arrival (it grows from its centre); hover 'yes' / 'no' / None lights a button; press 0..1 pushes the
    hovered one in. Returns the two buttons' boxes {'yes': (x, y, w, h), 'no': ...}."""
    s = S()
    e = C.out_back(C.clamp(k))
    out = {}
    if k <= 0:
        return out
    bw, bh = w * 0.4, h * 0.26
    gap = w * 0.06
    by = y + h * 0.62
    bx_no = x + (w - 2 * bw - gap) / 2
    bx_yes = bx_no + bw + gap
    out = {'no': (bx_no, by, bw, bh), 'yes': (bx_yes, by, bw, bh)}

    def body():
        look.block(ctx, lambda: C.rrect(ctx, x, y, w, h, s.radius), fill, shadow=False)
        from . import neon
        neon.line(ctx, lambda: C.rrect(ctx, x, y, w, h, s.radius), edge, 3, glow=1.6)
        C.log_box(ctx, x, y, w, h, tag)
        C.text_box(ctx, title, x + w * 0.06, y + h * 0.08, w * 0.88, h * 0.44, h * 0.16, s.col('paper'), 'display')
        for key, bx, lab, f in (('no', bx_no, no, no_fill), ('yes', bx_yes, yes, yes_fill)):
            lit = hover == key
            dip = press * 0.08 if lit else 0.0
            with C.at(ctx, bx + bw / 2, by + bh / 2, scale=1 + (0.06 if lit else 0) - dip):
                look.block(ctx, lambda: C.rrect(ctx, -bw / 2, -bh / 2, bw, bh, bh * 0.3), C.mixc(s.col(f), s.col('ink'), 0 if lit or hover is None else 0.45), shadow=False)
                if lit:
                    neon.line(ctx, lambda: C.rrect(ctx, -bw / 2, -bh / 2, bw, bh, bh * 0.3), 'paper', 2.5, glow=2.0)
                C.text_box(ctx, lab, -bw / 2, -bh / 2, bw, bh, bh * 0.42, s.col('paper') if s.col(f) != s.col('paper') else s.ink, 'display')
    with C.at(ctx, x + w / 2, y + h / 2, scale=max(0.01, e)):
        with C.at(ctx, -(x + w / 2), -(y + h / 2)):
            C.group(ctx, body, min(1.0, k * 3))
    return out


def post_it(ctx, x, y, w, lines, fill='accent', col='ink', rot=-0.04, lift=0.0, curl=0.0, fname='hand', tag='post-it'):
    """A square sticky note with handwritten lines, its top edge glued at (x, y) (the top-left corner), w wide.
    lift 0..1 peels its bottom up and away (it swings on its glued edge); curl 0..1 bends the bottom corner."""
    s = S()
    with C.at(ctx, x + w / 2, y, rot=rot + lift * 0.9, sy=1 - 0.6 * lift):
        def paper():
            ctx.move_to(-w / 2, 0); ctx.line_to(w / 2, 0)
            ctx.line_to(w / 2, w - curl * w * 0.18)
            ctx.curve_to(w / 2 - curl * w * 0.05, w - curl * w * 0.05, w / 2 - curl * w * 0.18, w, w / 2 - curl * w * 0.2, w)
            ctx.line_to(-w / 2, w); ctx.close_path()
        C.soft_shadow(ctx, 0, w * 1.02, w * 0.45, w * 0.04, 0.25 * (1 - lift))
        look.block(ctx, paper, fill, shadow=False)
        C.rect(ctx, -w / 2, 0, w, w * 0.16, C.alpha(s.ink, 0.06))
        with C.inside(ctx, -w / 2 + w * 0.08, w * 0.18, w * 0.84, w * 0.72, tag, pad=0):
            fn = fname if fname in C.FONTS else 'display'
            C.text_lines(ctx, lines, -w / 2 + w * 0.08, w * 0.18, w * 0.84, w * 0.72, w * 0.22, s.col(col), fn)


def ticket(ctx, x, y, w, h, key, title, fill='paper', col='ink', tagcol='primary', stamp=None, stamp_k=0.0, tag='ticket'):
    """A board card: a key ('BUG-12') in a coloured pill, a title, and a rubber stamp that slams on with stamp_k
    0..1 (it drops from a little larger, tilted, and leaves the ink at the end)."""
    s = S()
    look.block(ctx, lambda: C.rrect(ctx, x, y, w, h, h * 0.12), fill, shadow=False)
    C.log_box(ctx, x, y, w, h, tag)
    C.rect(ctx, x, y, h * 0.08, h, s.col(tagcol), 0)
    C.text_box(ctx, key, x + w * 0.06, y + h * 0.06, w * 0.5, h * 0.28, h * 0.14, s.col(tagcol), 'display', align='l')
    C.text_box(ctx, title, x + w * 0.06, y + h * 0.3, w * 0.88, h * 0.4, h * 0.24, s.col(col), 'display', align='l')
    if stamp and stamp_k > 0:
        e = C.clamp(stamp_k)
        sc = 1.6 - 0.6 * C.out_cubic(e)
        with C.at(ctx, x + w * 0.62, y + h * 0.78, scale=sc, rot=-0.12):
            sw, sh = w * 0.62, h * 0.3
            a = min(1.0, e * 2)
            C.group(ctx, lambda: (ctx.new_path(), C.rrect(ctx, -sw / 2, -sh / 2, sw, sh, sh * 0.15),
                                  C.stroke(ctx, s.col('alarm') if 'alarm' in s.colors else s.primary, 4)), a)
            with C.inside(ctx, -sw / 2, -sh / 2, sw, sh, 'stamp'):
                C.group(ctx, lambda: C.text_box(ctx, stamp, -sw / 2, -sh / 2, sw, sh, sh * 0.5,
                                                s.col('alarm') if 'alarm' in s.colors else s.primary, 'display'), a)


def search_box(ctx, x, y, w, h, query, typed=1.0, result=None, result_k=0.0, fill='paper', col='ink',
               result_col='alarm', tag='search'):
    """A search field with a magnifier: the query types in letter by letter (typed 0..1), a caret blinks at its
    end, and a result line drops under it (result_k 0..1)."""
    s = S()
    look.block(ctx, lambda: C.rrect(ctx, x, y, w, h, h / 2), fill, shadow=False)
    C.log_box(ctx, x, y, w, h, tag)
    mx, my, mr = x + h * 0.5, y + h * 0.46, h * 0.18
    ctx.new_path(); ctx.arc(mx, my, mr, 0, C.TAU); C.stroke(ctx, s.col('muted'), h * 0.06)
    ctx.new_path(); ctx.move_to(mx + mr * 0.7, my + mr * 0.7); ctx.line_to(mx + mr * 1.6, my + mr * 1.6); C.stroke(ctx, s.col('muted'), h * 0.06)
    n = int(round(len(query) * C.clamp(typed)))
    shown = query[:n]
    size = C.fit_size(query, w - h * 1.4, h * 0.46, 'display')
    with C.inside(ctx, x + h * 0.9, y, w - h * 1.2, h, 'query', pad=0):
        C.text(ctx, shown, x + h * 0.95, y + h * 0.5 + size * 0.36, size, s.col(col), 'display', 'l')
        cx = x + h * 0.98 + C.text_w(shown, size, 'display')
        blink = 1.0 if typed < 1 else (0.5 + 0.5 * math.cos(typed * 40))
        C.rect(ctx, cx, y + h * 0.22, 4, h * 0.56, C.alpha(s.col(col), blink))
    if result and result_k > 0:
        e = C.out_back(C.clamp(result_k))
        ry = y + h * 1.25 - (1 - e) * 30
        C.group(ctx, lambda: C.text_box(ctx, result, x, ry, w, h * 0.9, h * 0.55,
                                        s.col(result_col) if result_col in s.colors else s.primary, 'display'), min(1, result_k * 3))


def steering_wheel(ctx, x, y, r, rot=0.0, sy=1.0, rim='ink', trim='secondary', mark='accent', from_back=False, glow=1.0):
    """A sports steering wheel centred on (x, y), r its outer radius: a thick padded rim with a grip highlight, three
    spokes (3, 9 and 6 o'clock), a hub with a blank horn pad, and a centre mark at the top of the rim. rot turns it
    (radians); sy squashes it (0.5: seen at a slant, from in front of the car). from_back: the back of the wheel, as
    seen from outside through the windshield (no horn pad, the column boss in the middle)."""
    from motionkit import neon
    s = look.S()
    base = s.col(rim)
    lite = C.mixc(base, s.paper, 0.22)
    metal = s.colors.get('metal') or C.mixc(s.paper, s.ink, 0.45)
    t_ = r * 0.15                                          # the rim's thickness
    with C.at(ctx, x, y, sy=sy, rot=rot):
        for ang in (0.0, math.pi, math.pi / 2):            # spokes, under the rim
            w_ = r * (0.2 if ang != math.pi / 2 else 0.16)
            with C.at(ctx, 0, 0, rot=ang):
                ctx.new_path(); ctx.move_to(r * 0.18, -w_ / 2); ctx.line_to(r - t_ * 0.5, -w_ * 0.38)
                ctx.line_to(r - t_ * 0.5, w_ * 0.38); ctx.line_to(r * 0.18, w_ / 2); ctx.close_path()
                C.fill(ctx, C.mixc(base, metal, 0.18))
                C.line(ctx, [(r * 0.22, -w_ * 0.42), (r - t_, -w_ * 0.32)], C.alpha(s.paper, 0.18), max(1.0, r * 0.012))
        ctx.new_path(); ctx.arc(0, 0, r, 0, C.TAU); ctx.new_sub_path(); ctx.arc_negative(0, 0, r - t_, C.TAU, 0)
        C.fill(ctx, base)
        ctx.new_path(); ctx.arc(0, 0, r - t_ * 0.45, math.pi * 1.08, math.pi * 1.92)       # grip highlight on top
        C.stroke(ctx, C.alpha(lite, 0.55), t_ * 0.22)
        for a0 in (math.pi * 0.78, math.pi * 0.22):                                          # leather grips at 3 and 9
            ctx.new_path(); ctx.arc(0, 0, r - t_ / 2, a0 - 0.28, a0 + 0.28)
            C.stroke(ctx, C.mixc(base, s.ink, 0.35), t_ * 0.95, cap_round=False)
        ctx.new_path(); ctx.arc(0, 0, r - t_ / 2, -math.pi / 2 - 0.07, -math.pi / 2 + 0.07)   # the centre mark
        C.stroke(ctx, s.col(mark), t_ * 1.02, cap_round=False)
        hub = r * (0.3 if not from_back else 0.2)
        C.circle(ctx, 0, 0, hub, C.mixc(base, metal, 0.12 if not from_back else 0.3))
        if not from_back:
            C.circle(ctx, 0, 0, hub * 0.72, C.mixc(base, s.ink, 0.25))
            ctx.new_path(); ctx.arc(0, 0, hub * 0.72, math.pi * 1.1, math.pi * 1.6)
            C.stroke(ctx, C.alpha(s.paper, 0.25), max(1.0, r * 0.012))
        if glow:
            neon.line(ctx, lambda: (ctx.new_sub_path(), ctx.arc(0, 0, r, math.pi * 1.1, math.pi * 1.9)), trim, 2.2,
                      glow=1.2 * glow, a=0.55)


def lens(ctx, x, y, r, draw, mag=1.8, k=1.0, rim='ink', handle=True, glint='paper', bg='paper', tag='lens'):
    """A magnifying glass over (x, y): draw(ctx) (the picture under it, drawn the same way as outside) is drawn
    again inside the glass, `mag` times bigger about the centre, with a slight bulge shading at the rim. k 0..1
    grows the magnification in (the glass slides on at mag 1). The handle points down-right. bg: the colour laid
    inside the glass first, so the small picture under it never shows through (None when draw paints its own ground)."""
    s = S()
    m = 1 + (mag - 1) * C.inout(C.clamp(k))
    if handle:
        hx, hy = x + r * 0.72, y + r * 0.72
        with C.at(ctx, hx, hy, rot=-math.pi / 4):
            look.block(ctx, lambda: C.rrect(ctx, -r * 0.13, 0, r * 0.26, r * 0.95, r * 0.1), 'ink', shadow=False)
            look.block(ctx, lambda: C.rrect(ctx, -r * 0.16, r * 0.2, r * 0.32, r * 0.75, r * 0.12), 'primary', shadow=False)
    with C.clip(ctx, lambda: ctx.arc(x, y, r, 0, C.TAU)):
        if bg:
            C.rect(ctx, x - r, y - r, 2 * r, 2 * r, s.col(bg))
        ctx.save()
        ctx.translate(x, y); ctx.scale(m, m); ctx.translate(-x, -y)
        with C.bleed():                                      # a magnified copy, cropped by the glass on purpose:
            draw(ctx)                                        # the original under it is the one the checks read
        ctx.restore()
        import cairo as _cairo
        g = _cairo.RadialGradient(x, y, r * 0.55, x, y, r)
        g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.22)
        ctx.set_source(g); ctx.paint()
        ctx.new_path(); ctx.arc(x - r * 0.35, y - r * 0.35, r * 0.42, math.pi * 1.05, math.pi * 1.45)
        C.stroke(ctx, C.alpha(s.col(glint), 0.75), r * 0.07)
    ctx.new_path(); ctx.arc(x, y, r, 0, C.TAU)
    C.stroke(ctx, s.col(rim), max(6, r * 0.09))
    C.log_box(ctx, x - r, y - r, 2 * r, 2 * r, tag)


def receipt(ctx, x, y, w, h, title, rows, total, total_k=1.0, prev=None, fill='paper', col='ink', unit='', fname='display',
            torn=True, k=1.0, tag='receipt'):
    """A printed till receipt (a bill), top-left at (x, y): a title, rows of (label, amount) lines, a dashed rule and
    a TOTAL that rolls from prev to total as total_k goes 0 to 1 (ticker). k 0..1 prints it: the paper comes out from
    its top edge. A zig-zag torn bottom. unit is put before the total ('US$')."""
    s = S()
    hh = h * C.clamp(k)
    if hh < 2:
        return
    zz = w / 14

    def paper():
        ctx.move_to(x, y); ctx.line_to(x + w, y); ctx.line_to(x + w, y + hh)
        if torn:
            for i in range(14, 0, -1):
                ctx.line_to(x + (i - 0.5) * zz, y + hh - zz * 0.45); ctx.line_to(x + (i - 1) * zz, y + hh)
        else:
            ctx.line_to(x, y + hh)
        ctx.close_path()
    look.block(ctx, paper, fill, shadow=False, lw=4)
    C.log_box(ctx, x, y, w, hh, tag)
    with C.clip(ctx, paper):
        pad = w * 0.08
        ty = y - (h - hh)                                   # the print rides up with the paper
        C.text_box(ctx, title, x + pad, ty + h * 0.03, w - 2 * pad, h * 0.1, h * 0.06, s.col(col), fname)
        rh = h * 0.07
        for i, (a, b) in enumerate(rows):
            ry = ty + h * 0.16 + i * rh
            C.text_box(ctx, a, x + pad, ry, (w - 2 * pad) * 0.62, rh, rh * 0.5, C.alpha(s.col(col), 0.75), 'text', align='l')
            C.text_box(ctx, b, x + w * 0.5, ry, w * 0.5 - pad, rh, rh * 0.5, C.alpha(s.col(col), 0.75), 'text', align='r')
        ly = ty + h * 0.16 + len(rows) * rh + rh * 0.3
        for i in range(int((w - 2 * pad) // 18)):
            C.rect(ctx, x + pad + i * 18, ly, 10, 3, C.alpha(s.col(col), 0.6))
        size = min(h * 0.09, (w - 2 * pad) / max(4, len(unit) + len(commas(total)) + 1) * 1.6)
        C.text(ctx, 'TOTAL', x + pad, ly + size * 1.5, size * 0.55, s.col(col), fname, 'l')
        with C.inside(ctx, x + pad, ly + size * 1.7, w - 2 * pad, size * 1.5, 'receipt total', pad=0):
            if unit:
                C.text(ctx, unit, x + pad, ly + size * 3.0, size * 0.6, s.col(col), fname, 'l')
            ticker(ctx, total, x + w - pad - size * 0.12, ly + size * 3.0, size, k=total_k, prev=prev, fill=col, fname=fname, align='r')


def receipt_strip(ctx, pts, w, fill='paper', col='ink', t=0.0, folds=True, tag='receipt strip'):
    """A long receipt paper ribbon along a path of points (it hangs, piles, flows out of a window): w wide, faint
    print rows across it, a fold crease every so often. The film bends the path; the ribbon follows it."""
    s = S()
    if len(pts) < 2:
        return
    L = [(pts[0], (0.0, 0.0))]
    left, right = [], []
    for i, (px, py) in enumerate(pts):
        a = pts[max(0, i - 1)]
        b = pts[min(len(pts) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / d * w / 2, dx / d * w / 2
        left.append((px + nx, py + ny)); right.append((px - nx, py - ny))
    poly = left + right[::-1]
    look.block(ctx, lambda: C.poly(ctx, poly), fill, shadow=False, lw=4)
    acc = 0.0
    for i in range(1, len(pts)):
        (ax, ay), (bx, by) = pts[i - 1], pts[i]
        seg = math.hypot(bx - ax, by - ay)
        n = int((acc + seg) // 26) - int(acc // 26)
        for j in range(n):
            u = ((int(acc // 26) + j + 1) * 26 - acc) / max(seg, 1e-6)
            cx, cy = C.mix(ax, bx, u), C.mix(ay, by, u)
            lx, ly = C.mix(left[i - 1][0], left[i][0], u), C.mix(left[i - 1][1], left[i][1], u)
            rx, ry = C.mix(right[i - 1][0], right[i][0], u), C.mix(right[i - 1][1], right[i][1], u)
            row = int((acc + u * seg) // 26)
            ln = 0.35 + 0.4 * ((row * 37) % 11) / 11
            C.line(ctx, [(C.mix(lx, rx, 0.12), C.mix(ly, ry, 0.12)), (C.mix(lx, rx, 0.12 + 0.76 * ln), C.mix(ly, ry, 0.12 + 0.76 * ln))],
                   C.alpha(s.col(col), 0.28), 4)
            if folds and row % 9 == 0:
                C.line(ctx, [(lx, ly), (rx, ry)], C.alpha(s.col(col), 0.35), 2)
        acc += seg
    C.log_box(ctx, min(p[0] for p in poly), min(p[1] for p in poly), 1, 1, tag)


def credit_card(ctx, x, y, w, fill='secondary', col='paper', number='•••• 4242', name='', rot=0.0, tag='card'):
    """A bank card w wide (the 85.6 x 54 shape) centred on (x, y): a chip, a contactless mark, a number and a name
    line (the film passes the words)."""
    s = S()
    h = w * 0.63
    with C.at(ctx, x, y, rot=rot):
        look.block(ctx, lambda: C.rrect(ctx, -w / 2, -h / 2, w, h, w * 0.06), fill, shadow=False)
        C.log_box(ctx, x - w / 2, y - h / 2, w, h, tag)
        look.block(ctx, lambda: C.rrect(ctx, -w * 0.38, -h * 0.18, w * 0.16, h * 0.22, w * 0.02), 'accent', shadow=False, lw=3)
        for i in range(3):
            ctx.new_path(); ctx.arc(-w * 0.12, -h * 0.07, w * (0.03 + 0.03 * i), -0.6, 0.6)
            C.stroke(ctx, s.col(col), max(2, w * 0.012))
        with C.inside(ctx, -w * 0.42, h * 0.08, w * 0.84, h * 0.36, tag + ' text', pad=0):
            C.text_box(ctx, number, -w * 0.42, h * 0.08, w * 0.84, h * 0.2, h * 0.13, s.col(col), 'display', align='l')
            if name:
                C.text_box(ctx, name, -w * 0.42, h * 0.28, w * 0.84, h * 0.15, h * 0.09, s.col(col), 'text', align='l')


def key(ctx, x, y, size, rot=0.0, fill='accent', col='ink', label=None, shine=0.0, t=0.0, tag='key'):
    """An old-fashioned key, its bow (the ring) centred on (x, y), `size` long, pointing right before rot. label is
    written on a tag tied to the bow (an API KEY); shine 0..1 adds rays and glints round it."""
    s = S()
    r = size * 0.2
    with C.at(ctx, x, y, rot=rot):
        if shine > 0:
            for i in range(12):
                a = i / 12 * C.TAU + t * 0.4
                ln = size * (0.55 + 0.2 * (i % 2)) * shine
                C.line(ctx, [(size * 0.3 + math.cos(a) * size * 0.3, math.sin(a) * size * 0.3),
                             (size * 0.3 + math.cos(a) * (size * 0.3 + ln), math.sin(a) * (size * 0.3 + ln))],
                       C.alpha(s.col(fill), 0.7 * shine), max(3, size * 0.03))

        def shape():
            ctx.new_sub_path(); ctx.arc(0, 0, r, 0, C.TAU)
            ctx.new_sub_path(); ctx.arc_negative(0, 0, r * 0.45, C.TAU, 0)
            C.rrect(ctx, r * 0.85, -size * 0.05, size * 0.95 - r * 0.85, size * 0.1, size * 0.03)
            ctx.rectangle(size * 0.68, size * 0.03, size * 0.07, size * 0.12)
            ctx.rectangle(size * 0.82, size * 0.03, size * 0.07, size * 0.17)
        ctx.set_fill_rule(1)
        look.block(ctx, shape, fill, shadow=False, lw=max(3, size * 0.035))
        ctx.set_fill_rule(0)
        C.circle(ctx, -r * 0.45, -r * 0.45, r * 0.18, C.alpha(s.paper, 0.8))
        if label:
            tw = size * 0.62
            th = tw * 0.42
            C.line(ctx, [(-r * 0.6, r * 0.6), (-r * 1.1, r * 1.5)], s.col(col), max(2, size * 0.015))
            with C.at(ctx, -r * 1.1, r * 1.5 + th / 2, rot=0.15):
                look.block(ctx, lambda: C.rrect(ctx, -tw / 2, -th / 2, tw, th, th * 0.2), 'paper', shadow=False, lw=3)
                with C.inside(ctx, -tw / 2, -th / 2, tw, th, tag + ' label'):
                    C.text_box(ctx, label, -tw / 2, -th / 2, tw, th, th * 0.42, s.col(col), 'display')


def padlock(ctx, x, y, size, open_=0.0, fill='accent', body='primary', turn=0.0, tag='lock'):
    """A padlock centred on (x, y), its body `size` wide: the shackle lifts and swings open as open_ goes 0 to 1;
    turn 0..1 turns the keyhole a quarter (a key turning in it)."""
    s = S()
    w, h = size, size * 0.8
    lift = size * 0.22 * C.clamp(open_ * 2)
    swing = 0.9 * C.clamp(open_ * 2 - 1)
    with C.at(ctx, x - w * 0.3, y - h / 2 - lift, rot=-swing):
        ctx.new_path(); ctx.arc(w * 0.3, 0, w * 0.3, math.pi, 0)
        ctx.line_to(w * 0.6, h * 0.25); ctx.move_to(0, h * 0.25); ctx.line_to(0, 0)
        C.stroke(ctx, s.ink, w * 0.16); C.stroke(ctx, s.col('metal') if 'metal' in s.colors else s.muted, w * 0.09)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - h / 2, w, h, w * 0.12), body, shadow=False)
    C.log_box(ctx, x - w / 2, y - h / 2, w, h, tag)
    with C.at(ctx, x, y + h * 0.05, rot=turn * math.pi / 2):
        C.circle(ctx, 0, -h * 0.06, w * 0.09, s.ink)
        C.rect(ctx, -w * 0.035, -h * 0.06, w * 0.07, h * 0.22, s.ink)


def stamp(ctx, s_, x, y, size, k=1.0, col='primary', rot=-0.14, fname='display', tag='stamp'):
    """A rubber stamp mark centred on (x, y) (RESOLVIDO, PAID, + 2%): a double-ruled box round the word. k 0..1
    slams it: it drops from bigger and tilted, lands with a squash at k=0.6 and leaves the ink a little rough."""
    if k <= 0:
        return
    s = S()
    c = s.col(col)
    e = C.clamp(k / 0.6)
    sc = 1.7 - 0.7 * C.out_cubic(e)
    sq = 1.0   # no squash on the landing: the drop in size is the impact (owner, 13 Dec: avoid squishing things)
    ctx.save(); ctx.identity_matrix(); ctx.new_path()             # the word's own ink box, so it sits dead centre
    C.text_path(ctx, s_, 0, 0, size, fname, 'c')
    ix0, iy0, ix1, iy1 = ctx.path_extents()
    ctx.new_path(); ctx.restore()
    tw, th = ix1 - ix0, iy1 - iy0
    base, shift = -(iy0 + iy1) / 2, -(ix0 + ix1) / 2
    w, h = tw + size * 0.9, th + size * 0.75
    with C.at(ctx, x, y, scale=sc, rot=rot - 0.2 * (1 - e), sx=1 / sq, sy=sq):
        C.group(ctx, lambda: (
            C.rect(ctx, -w / 2, -h / 2, w, h, C.alpha(c, 0.0)),
            ctx.new_path(), C.rrect(ctx, -w / 2, -h / 2, w, h, size * 0.18), C.stroke(ctx, c, size * 0.1),
            ctx.new_path(), C.rrect(ctx, -w / 2 + size * 0.16, -h / 2 + size * 0.16, w - size * 0.32, h - size * 0.32, size * 0.1),
            C.stroke(ctx, c, size * 0.04),
            C.text(ctx, s_, shift, base, size, c, fname, 'c')), min(1.0, 0.4 + e))   # centred on the word's ink, not on a guessed cap height
    C.log_box(ctx, x - w / 2, y - h / 2, w, h, tag)
