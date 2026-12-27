"""Things promos are made of: app windows, chat rows, toasts, stat cards, charts, badges. All drawn in the look,
all laid out by containers (text is centred, fitted and padded by code), all logged for the safe check.

Each takes a position and a size and an optional 0..1 `k` for how far it has arrived or grown.
"""
import math
from collections.abc import Callable
from dataclasses import dataclass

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
    lag = min(0.08, 0.4 / max(1, n - 1))             # the last bar starts by 0.4, so that it is whole at k = 1 too
    C.log_box(ctx, x, y, w, h, tag)
    for i, v in enumerate(values):
        bx = x + i * bw * (1 + gap)
        bh = max(6.0, (h - lab_h) * v / vmax * C.out_cubic(C.lin(k, i * lag, 0.6 + i * lag)))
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
    look.block(ctx, lambda: (ctx.new_sub_path(), ctx.arc(hx, hy, hr + h * 0.055, 0, C.TAU), ctx.new_sub_path(),
                             ctx.arc_negative(hx, hy, hr - h * 0.055, C.TAU, 0)), fill, shadow=False)    # the handle: a thick
    # ring, half of it inside the body, outlined only where the brand outlines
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
    out = h * 0.295                                       # how far the handle stands out, on its own side
    left = max(w * 0.3 if saucer else 0.0, out if side < 0 else 0.0)
    right = max(w * 0.3 if saucer else 0.0, out if side > 0 else 0.0)
    C.log_box(ctx, x - w / 2 - left, y - h, w + left + right, h, tag or 'mug')


def ticker(ctx, value, x, y, size, k=1.0, prev=None, fill='ink', fname='display', align='c', commas_=True, tag='ticker', title=False):
    """A counter whose digits roll to the new value: fixed-width digit slots, each digit that changes slides up out of
    its slot as the new one slides in (k 0..1 eases the roll). value / prev: the numbers after and before; x, y: the
    anchor (align 'c', 'l' or 'r'), y the baseline; size the cap height. A number never changes in one frame.
    title: the digits are drawn like look.title, with the brand's outline and hard shadow."""
    s = S()
    col = s.col(fill)
    new = commas(value) if commas_ else str(int(round(value)))
    old = (commas(prev) if commas_ else str(int(round(prev)))) if prev is not None else new
    width = max(len(new), len(old))
    new, old = new.rjust(width), old.rjust(width)
    dw = max(C.text_w(d, size, fname) for d in '0123456789')
    cw = C.text_w(SEP, size, fname)
    room = lambda ch: cw if ch == SEP else dw if ch.strip() else 0.0
    grown = C.smooth(C.clamp(k))                          # a place that is new, or gone, opens or closes with the roll
    slots = [C.mix(room(a), room(b), grown) for a, b in zip(old, new)]
    total = sum(slots)
    x0 = x - total / 2 if align == 'c' else x if align == 'l' else x - total
    e = C.inout(C.clamp(k))
    h = size * 1.45                                       # a digit travels out of its window (one digit, and room for the comma)
    edge = size * 0.25 if title else 4                    # room for the shadow

    def put(ch, cx, cy, a=1.0):
        if title:
            C.group(ctx, lambda: look.title(ctx, ch, cx, cy, size, fill, fname), a)
        else:
            C.text(ctx, ch, cx, cy, size, C.alpha(col, a), fname, 'c')
    with C.clip(ctx, lambda: ctx.rectangle(x0 - edge, y - size * 1.18, total + 2 * edge, size * 1.5 + edge - 4)):
        cx = x0
        for i, (a, b) in enumerate(zip(old, new)):
            w = slots[i]
            if a == b:
                if b.strip():
                    put(b, cx + w / 2, y)
            else:
                ee = C.clamp(e * 1.15 - 0.15 * (width - 1 - i) / max(1, width))    # the last digits roll first
                if a.strip() and ee < 1:
                    put(a, cx + w / 2, y - h * ee, C.clamp(1 - 1.35 * ee))       # gone before it meets the edge of its window
                if b.strip() and ee > 0:
                    put(b, cx + w / 2, y + h * (1 - ee), ee)
            cx += w
    C.log_box(ctx, x0, y - size, total, size, tag)


def rolling(ctx, value, prev, k, x, y, size, fill='ink', fname='display', align='c', prefix='', suffix='', commas_=True,
            tag='count', title=False):
    """a number with its signs ('$' before it, '%' after it) that rolls from prev to value as k goes 0..1, like
    ticker(); the whole of it stays on its anchor. x, y: the anchor (align 'c', 'l' or 'r') and the baseline"""
    s = S()
    new, old = (commas(v) if commas_ else str(int(round(v))) for v in (value, prev))
    dw = max(C.text_w(d, size, fname) for d in '0123456789')
    width = lambda v: sum(C.text_w(SEP, size, fname) if ch == SEP else dw for ch in v)
    nw = C.mix(width(old), width(new), C.smooth(C.clamp(k)))     # a new digit widens the number smoothly, never in one frame
    pw, sw = (C.text_w(a, size, fname) + size * 0.05 if a else 0.0 for a in (prefix, suffix))
    total = pw + nw + sw
    x0 = x - total / 2 if align == 'c' else x if align == 'l' else x - total
    ticker(ctx, value, x0 + pw + nw, y, size, k=k, prev=prev, fill=fill, fname=fname, align='r', commas_=commas_, tag=tag, title=title)
    for a, ax, al in ((prefix, x0, 'l'), (suffix, x0 + total, 'r')):
        if a:
            (look.title if title else C.text)(ctx, a, ax, y, size, fill if title else s.col(fill), fname, al)


def count(ctx, value, t, x, y, size, fill='ink', fname='display', align='c', suffix='', step=0.2, roll=0.12,
          commas_=True, tag='count', title=False, prefix=''):
    """A number that climbs (3% to 100%, 3 to 3.000 requests): value(t) is read every `step` seconds and each new
    reading rolls in over `roll` seconds like ticker(), so it reads between rolls and no digit pops in one frame.
    x, y: the anchor (align 'c', 'l' or 'r') and baseline; suffix ('%', '/s') is set after the number, prefix ('+', '$') before it;
    title as ticker()."""
    t0 = math.floor(t / step) * step
    cur, prev = int(round(value(t0))), int(round(value(t0 - step)))
    rolling(ctx, cur, prev, (t - t0) / roll, x, y, size, fill, fname, align, prefix, suffix, commas_, tag, title)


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


@dataclass(frozen=True)
class ExplodedPart:
    """One layer in an exploded view. draw(ctx, travel) paints around (0, 0) and may return an anchor()."""
    draw: Callable
    rest: tuple
    apart: tuple
    depth: float = 0
    arc: tuple = (0, 0)
    label: str = ''
    box: tuple = ()

    def __post_init__(self):
        if not callable(self.draw) or not math.isfinite(self.depth):
            raise ValueError('a part needs a drawing function and a finite depth')
        for point in (self.rest, self.apart, self.arc):
            if len(point) != 2 or not all(map(math.isfinite, point)):
                raise ValueError('rest, apart and arc must each be a finite (x, y)')
        if not isinstance(self.label, str) or (self.label and not self.label.strip()) or bool(self.label) != bool(self.box):
            raise ValueError('supply both a label and a screen box, or neither')
        if self.box and (len(self.box) != 4 or not all(map(math.isfinite, self.box)) or min(self.box[2:]) <= 0):
            raise ValueError('a label box needs finite (x, y, width, height) with positive size')

    def pose(self, t):
        """Return x, y and eased travel at local progress t. The arc is a midpoint offset in drawing units."""
        if not math.isfinite(t):
            raise ValueError('part progress must be finite')
        u = C.smooth(t)
        if u == 0 or u == 1:
            x, y = self.apart if u else self.rest
        else:
            bow = 4 * u * (1 - u)
            x, y = (C.mix(a, b, u) + bend * bow for a, b, bend in zip(self.rest, self.apart, self.arc))
        return x, y, u


def exploded(ctx, parts, k, *, stagger=0.48, size=24, fname='text', col='ink', lw=2):
    """Draw parts leaving in list order, behind to front by depth. Wind k from 0 to 1 and back to reassemble.

    stagger is the fraction of the motion between the first and last departures. Label boxes use
    screen coordinates. A part may return anchor(ctx, x, y) to attach its leader away from the centre.
    Returns (x, y, travel) for each part in input order. See docs/EXPLODED.md.
    """
    if not math.isfinite(k) or not 0 <= stagger < 1:
        raise ValueError('use finite progress and a stagger in [0, 1)')
    if not all(math.isfinite(v) and v > 0 for v in (size, lw)):
        raise ValueError('text size and line width must be finite and positive')
    parts = tuple(parts)
    if not all(isinstance(p, ExplodedPart) for p in parts):
        raise TypeError('expected ExplodedPart entries')
    lag = stagger if len(parts) > 1 else 0
    k = C.clamp(k)
    spacing = lag / max(1, len(parts) - 1)
    poses = [p.pose(k if k in (0, 1) else (k - spacing * i) / (1 - lag)) for i, p in enumerate(parts)]
    labels = []
    path = ctx.copy_path()
    ctx.save()
    try:
        for i in sorted(range(len(parts)), key=lambda j: parts[j].depth):
            p = parts[i]
            x, y, u = poses[i]
            ctx.new_path()
            with C.at(ctx, x, y):
                centre = anchor(ctx, 0, 0)
                pin = p.draw(ctx, u)
            if p.box and u > 0.65:
                labels.append((p, centre if pin is None else pin, u))

        ctx.identity_matrix()
        ctx.scale(C.RS, C.RS)
        for p, pin, u in labels:
            x, y, w, h = p.box
            start = (C.clamp(pin[0], x, x + w), C.clamp(pin[1], y, y + h))
            ink = C.alpha(S().col(col), C.smooth(C.lin(u, 0.65, 1)))
            connector(ctx, start, pin, bend=0, col=ink, lw=lw, head=0, gap=0)
            ctx.new_path()
            ctx.arc(*pin, lw * 1.75, 0, C.TAU)
            C.fill(ctx, ink)
            C.text_box(ctx, p.label, x, y, w, h, size, ink, fname)
    finally:
        ctx.restore()
        ctx.new_path()
        ctx.append_path(path)
    return poses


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
    along = lambda k0, k1: (ctx.arc if a1 < a0 else ctx.arc_negative)(cx, cy, r * 0.8, -ang(k0), -ang(k1))    # (y runs down)
    C.log_box(ctx, cx - r, cy - r, 2 * r, 2 * r, tag)
    # bezel and face
    look.block(ctx, lambda: ctx.arc(cx, cy, r, 0, C.TAU), C.mixc(col('ink'), col('metal') if 'metal' in s.colors else col('muted'), 0.35), shadow=False)
    look.block(ctx, lambda: ctx.arc(cx, cy, r * 0.92, 0, C.TAU), _cn(face, 'ink'), shadow=False)
    from . import neon
    # the lit arc up to the needle, the red zone at the end
    vk = C.clamp(v)
    if vk > 0.002:
        neon.line(ctx, lambda: (ctx.new_sub_path(), along(0.0, vk)), arc, r * 0.035, glow=1.6, a=glow)
    ctx.new_path(); along(red, 1.0)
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
    px, py = cx - pw / 2, cy + r * 0.36                      # under the first and last numbers of the dial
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
        with C.inside(ctx, cx - vw / 2, cy + r * 0.57, vw, vh, 'reading'):
            sz = C.fit_size(value, vw * 0.9, vh * 0.6, 'display')     # room all round (owner, 14 Dec)
            C.text(ctx, value, cx, cy + r * 0.57 + vh * 0.5 + sz / 2, sz, col('paper'), 'display', 'c')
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
        look.block(ctx, lambda: C.rrect(ctx, x, y, w, h, s.radius), _cn(fill, 'ink'), shadow=False)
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
    with C.clip(ctx, lambda: C.rrect(ctx, x, y, w, h, h * 0.12)):         # the coloured edge keeps the card's corners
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
            torn=True, k=1.0, tag='receipt', up=False):
    """A printed till receipt (a bill), top-left at (x, y): a title, rows of (label, amount) lines, a dashed rule and
    a TOTAL that rolls from prev to total as total_k goes 0 to 1 (ticker). k 0..1 prints it: the paper comes out from
    its top edge. A zig-zag torn bottom. unit is put before the total ('US$'). up=True: it rises out of a slot at its
    BOTTOM edge instead (`card_machine` returns its slot), the torn edge and the title first."""
    s = S()
    hh = h * C.clamp(k)
    if hh < 2:
        return
    zz = w / 14
    if up:
        y = y + h - hh

    def paper():
        if up:
            ctx.move_to(x, y + hh); ctx.line_to(x, y)
            for i in range(14):
                ctx.line_to(x + (i + 0.5) * zz, y + (zz * 0.45 if torn else 0)); ctx.line_to(x + (i + 1) * zz, y)
            ctx.line_to(x + w, y + hh); ctx.close_path()
            return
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
        ty = y if up else y - (h - hh)                      # the print rides with the paper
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


def receipt_drift(ctx, x0, x1, y, h, seed=1, w=58, full=None, fill='paper', shade='muted', tag='receipt drift'):
    """A drift of receipt paper on the floor from x0 to x1 (the floor at y), its top about h above it: loops of
    `receipt_strip` over a mound, darker at the back. For one that grows, move h and give full= the height it ends at,
    so it keeps the same loops all the way. Draw it before what stands in front of it."""
    s = S()
    if h < 4:
        return
    r = C.rnd(seed)
    n = max(4, int((x1 - x0) / 60))
    top = [(C.mix(x0, x1, i / n), y - h * max(0.0, math.sin(math.pi * i / n)) ** 0.55 * (0.78 + 0.22 * math.sin(i * 1.7 + seed)))
           for i in range(n + 1)]

    def mound():
        ctx.new_path(); ctx.move_to(x0, y)
        for (px, py), (qx, qy) in zip(top, top[1:]):
            ctx.curve_to((px + qx) / 2, py, (px + qx) / 2, qy, qx, qy)
        ctx.close_path()
    mound(); C.fill(ctx, C.mixc(s.col(fill), s.col(_cn(shade, 'ink')), 0.42))
    C.log_box(ctx, x0, y - h, x1 - x0, h, tag)
    m = max(3, int((full or h) / 34))
    wide = abs(x1 - x0) / 700
    for j in range(m):
        v = j / m
        yy, half = y - h * 0.9 * (1 - v), 0.48 * (0.45 + 0.55 * v ** 0.6)
        a, b = C.mix(x0, x1, 0.5 - half), C.mix(x0, x1, 0.5 + half)
        ph, f, ww = r.uniform(0, 6), r.uniform(1.6, 3.2) * wide, w * r.uniform(0.75, 1.0)
        amp = min(h * 0.12, 26)
        pts = [(C.mix(a, b, q / 60) + 26 * math.sin(q * 0.42 + ph), min(y - ww * 0.3, yy + amp * math.sin(q / 60 * math.tau * f + ph)))
               for q in range(61)]
        receipt_strip(ctx, pts, ww, C.mixc(s.col(fill), s.col(_cn(shade, 'ink')), C.clamp(0.26 - 0.24 * v + 0.10 * (j % 2))), folds=False,
                      tag=tag + ' loop')


def card_machine(ctx, x, y, w, label='', total='', lit=1.0, press=0.0, digit=4, rot=0.0, body='ink', key='paper', screen='secondary', tag='card machine'):
    """A card payment machine w wide standing on (x, y): a screen with one or two centred lines (label, total), nine
    keys and the three coloured ones, a paper slot at the top. lit 0..1 the screen's light, press 0..1 pushes key
    `digit` (0 to 8). Returns the middle of the slot: put a `receipt(up=True)` there, its bottom edge on it, and draw it
    before the machine."""
    s = S()
    h = w * 1.5
    b = s.col(body)
    dark = C.shade(b, -0.35)
    with C.at(ctx, x, y, rot=rot):
        def case():
            ctx.new_path(); ctx.move_to(-w * 0.42, 0)
            ctx.curve_to(-w * 0.5, -h * 0.3, -w * 0.5, -h * 0.7, -w * 0.46, -h * 0.94)
            ctx.curve_to(-w * 0.44, -h, w * 0.44, -h, w * 0.46, -h * 0.94)
            ctx.curve_to(w * 0.5, -h * 0.7, w * 0.5, -h * 0.3, w * 0.42, 0)
            ctx.curve_to(w * 0.3, h * 0.02, -w * 0.3, h * 0.02, -w * 0.42, 0); ctx.close_path()
        look.block(ctx, case, body, shadow=False)
        C.log_box(ctx, -w / 2, -h, w, h, tag)
        C.rrect(ctx, -w * 0.36, -h * 0.985, w * 0.72, h * 0.045, w * 0.03); C.fill(ctx, dark)
        look.block(ctx, lambda: C.rrect(ctx, -w * 0.36, -h * 0.88, w * 0.72, h * 0.31, w * 0.05),
                   C.mixc(dark, s.col(screen), 0.25 + 0.75 * C.clamp(lit)), shadow=False, lw=3)
        rows = [q for q in (label, total) if q]
        with C.inside(ctx, -w * 0.33, -h * 0.86, w * 0.66, h * 0.27, tag + ' screen', pad=0):
            for i, q in enumerate(rows):
                rh = h * 0.27 / len(rows)
                C.text_box(ctx, q, -w * 0.33, -h * 0.86 + i * rh, w * 0.66, rh, w * (0.11 if i == 0 else 0.095), C.alpha(s.col('paper'), C.clamp(0.25 + lit)),
                           'display' if i == 0 else 'text')
        kw, kh = w * 0.18, h * 0.075
        for i in range(12):
            q, rr = i % 3, i // 3
            on = C.clamp(press) if i == digit else 0.0
            c = (C.mixc(b, s.col(key), 0.35 + 0.65 * on) if i < 9 else s.col(_cn(('alarm', 'accent', 'ok')[q], ('primary', 'accent', 'secondary')[q])))
            kx, ky = (q - 1) * w * 0.24, -h * (0.485 - rr * 0.115) + 3 * on
            look.block(ctx, lambda kx=kx, ky=ky: C.rrect(ctx, kx - kw / 2, ky - kh / 2, kw, kh, kh * 0.4), c, shadow=False, lw=2)
    return x + math.sin(rot) * h * 0.96, y - math.cos(rot) * h * 0.96


def credit_card(ctx, x, y, w, fill='secondary', col='paper', number='•••• 4242', name='', rot=0.0, tag='card'):
    """A bank card w wide (the 85.6 x 54 shape) centred on (x, y): a chip, a contactless mark, a number and a name
    line (the film passes the words)."""
    s = S()
    h = w * 0.63
    with C.at(ctx, x, y, rot=rot):
        look.block(ctx, lambda: C.rrect(ctx, -w / 2, -h / 2, w, h, w * 0.06), fill, shadow=False)
        C.log_box(ctx, -w / 2, -h / 2, w, h, tag)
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
            for i in range(12):                                      # rays from an oval that goes round the whole key
                a = i / 12 * C.TAU + t * 0.4
                ln = size * (0.55 + 0.2 * (i % 2)) * shine
                x0, y0 = size * 0.375 + math.cos(a) * size * 0.68, math.sin(a) * size * 0.32
                C.line(ctx, [(x0, y0), (x0 + math.cos(a) * ln, y0 + math.sin(a) * ln)],
                       C.alpha(s.col(fill), 0.7 * shine), max(3, size * 0.03))

        def shape():                                                 # one line round the bow, the shaft and its teeth
            a, b, c = size * 0.05, size * 0.95, size * 0.03          # the shaft's half width, its end, its corners
            ctx.new_sub_path(); ctx.arc(0, 0, r, math.asin(a / r), C.TAU - math.asin(a / r))
            ctx.arc(b - c, -a + c, c, -math.pi / 2, 0); ctx.arc(b - c, a - c, c, 0, math.pi / 2)
            for x0, deep in ((0.82, 0.2), (0.68, 0.15)):
                for px, py in ((x0 + 0.07, 0.05), (x0 + 0.07, deep), (x0, deep), (x0, 0.05)):
                    ctx.line_to(size * px, size * py)
            ctx.close_path()
            ctx.new_sub_path(); ctx.arc_negative(0, 0, r * 0.45, C.TAU, 0)
        look.block(ctx, shape, fill, shadow=False, lw=max(3, size * 0.035))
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
    """A padlock centred on (x, y), its body `size` wide: the shackle lifts out on one side (open_ to 0.5), then turns
    round its other leg, which stays in the body (to 1);
    turn 0..1 turns the keyhole a quarter (a key turning in it)."""
    s = S()
    w, h = size, size * 0.8
    lift = size * 0.32 * C.smooth(C.clamp(open_ * 2))
    turned = math.cos(2.4 * C.smooth(C.clamp(open_ * 2 - 1)))              # how wide the turning shackle looks
    metal = s.col('metal') if 'metal' in s.colors else s.muted
    for col, lw in ((s.ink, 0.16), (metal, 0.09)) if s.outline else ((metal, 0.15),):
        ctx.new_path(); ctx.save(); ctx.translate(x - w * 0.3, y - h / 2 - lift); ctx.scale(turned or 1e-3, 1)
        ctx.move_to(0, lift + h * 0.25); ctx.line_to(0, 0)                 # the leg that stays in
        ctx.arc(w * 0.3, 0, w * 0.3, math.pi, 0); ctx.line_to(w * 0.6, h * 0.25)
        ctx.restore(); C.stroke(ctx, col, w * lw)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - h / 2, w, h, w * 0.12), body, shadow=False)
    C.log_box(ctx, x - w / 2, y - h / 2, w, h, tag)
    with C.at(ctx, x, y + h * 0.05, rot=turn * math.pi / 2):
        C.circle(ctx, 0, -h * 0.06, w * 0.09, s.ink)
        C.rect(ctx, -w * 0.035, -h * 0.06, w * 0.07, h * 0.22, s.ink)


def stamp(ctx, s_, x, y, size, k=1.0, col='primary', rot=-0.14, fname='display', tag='stamp'):
    """A rubber stamp mark centred on (x, y) (RESOLVIDO, PAID, + 2%): a double-ruled box round the word. k 0..1
    slams it: it drops from bigger and tilted and lands at k=0.6."""
    if k <= 0:
        return
    s = S()
    c = s.col(col)
    e = C.clamp(k / 0.6)
    sc = 1.7 - 0.7 * C.out_cubic(e)
    # no squash on the landing: the drop in size is the impact (owner, 13 Dec: avoid squishing things)
    ctx.save(); ctx.identity_matrix(); ctx.new_path()             # the word's own ink box, so it sits dead centre
    C.text_path(ctx, s_, 0, 0, size, fname, 'c')
    ix0, iy0, ix1, iy1 = ctx.path_extents()
    ctx.new_path(); ctx.restore()
    tw, th = ix1 - ix0, iy1 - iy0
    base, shift = -(iy0 + iy1) / 2, -(ix0 + ix1) / 2
    w, h = tw + size * 0.9, th + size * 0.75
    with C.at(ctx, x, y, scale=sc, rot=rot - 0.2 * (1 - e)):
        C.group(ctx, lambda: (
            ctx.new_path(), C.rrect(ctx, -w / 2, -h / 2, w, h, size * 0.18), C.stroke(ctx, c, size * 0.1),
            ctx.new_path(), C.rrect(ctx, -w / 2 + size * 0.16, -h / 2 + size * 0.16, w - size * 0.32, h - size * 0.32, size * 0.1),
            C.stroke(ctx, c, size * 0.04),
            C.text(ctx, s_, shift, base, size, c, fname, 'c')), min(1.0, 0.4 + e))   # centred on the word's ink, not on a guessed cap height
    C.log_box(ctx, x - w / 2, y - h / 2, w, h, tag)


# ---------- app screens (round 2) ----------
# Each is a card sized by its width w (u = w / 100), that holds what it writes (core.inside: the containment check
# reports words that poke out, crowd its edge or overlap), returns its box and the anchors a film needs, and takes
# its animation states as plain numbers. The words are the film's; the sheet's samples are generic.

def _cn(name, fb='muted'):
    """a brand colour by name, or the fallback's when this brand has no colour by that name"""
    s = S()
    if isinstance(name, tuple):
        return name
    return s.col(name) if name in s.colors else s.col(fb) if fb in s.colors else s.ink


def _hair(a=0.1):
    """ink at a low alpha: the hairlines, empty tracks and placeholders of a screen"""
    return C.alpha(S().ink, a)


def _on_col(c):
    """the text colour (ink or paper) that reads best on the colour c"""
    s = S()
    from .style import contrast
    return s.ink if contrast(c, s.ink) >= contrast(c, s.paper) else s.paper


def money(v, unit='$'):
    """an amount with two decimals and the unit in front: 1234.5 as '$1,234.50' (SEP '.' gives '$1.234,50')"""
    v = round(v, 2)                          # a hair under nothing is $0.00, not -$0.00
    t = f'{abs(v):,.2f}'
    if SEP == '.':
        t = t.replace(',', '#').replace('.', ',').replace('#', '.')
    return ('-' if v < 0 else '') + unit + t


def _tick(ctx, cx, cy, r, col, lw, k=1.0):
    """a check mark centred on (cx, cy), r its half width, drawn on as k goes 0..1"""
    pts = [(cx - r, cy), (cx - r * 0.3, cy + r * 0.65), (cx + r, cy - r * 0.7)]
    l1 = math.dist(pts[0], pts[1]); l2 = math.dist(pts[1], pts[2])
    d = C.clamp(k) * (l1 + l2)
    if d <= 0:
        return
    ctx.new_path(); ctx.move_to(*pts[0])
    if d <= l1:
        f = d / l1
        ctx.line_to(pts[0][0] + (pts[1][0] - pts[0][0]) * f, pts[0][1] + (pts[1][1] - pts[0][1]) * f)
    else:
        f = (d - l1) / l2
        ctx.line_to(*pts[1]); ctx.line_to(pts[1][0] + (pts[2][0] - pts[1][0]) * f, pts[1][1] + (pts[2][1] - pts[1][1]) * f)
    ctx.set_line_cap(1); ctx.set_line_join(1)
    C.stroke(ctx, col, lw)


def toggle(ctx, x, y, h, on=1.0, col='secondary', tag='switch'):
    """A switch h tall and 1.8 h wide, its top left at (x, y). on 0..1 slides the knob across and fills the track
    with col (a film animates on from 0 to 1 to flip it). Returns its box (x, y, w, h)."""
    s = S()
    w = h * 1.8
    e = C.inout(C.clamp(on))
    track = C.mixc(C.mixc(s.ink, s.paper, 0.84), _cn(col, 'primary'), e)
    look.block(ctx, lambda: C.rrect(ctx, x, y, w, h, h / 2), track, shadow=False)
    r = h * 0.4
    kx = x + h / 2 + (w - h) * e
    C.circle(ctx, kx, y + h / 2 + h * 0.05, r, _hair(0.12))
    look.block(ctx, lambda: ctx.arc(kx, y + h / 2, r, 0, C.TAU), s.paper, shadow=False)
    C.log_box(ctx, x, y, w, h, tag)
    return (x, y, w, h)


def button(ctx, x, y, w, h, label, press=0.0, done=0.0, fill='primary', tag=None):
    """A rounded button with its label centred. press 0..1 pushes it in (it sinks a little, its lip and shadow go,
    it darkens; animate it up and back down for a click); done 0..1 swaps the label for a tick. Returns its box."""
    s = S()
    c = _cn(fill, 'primary')
    p = C.clamp(press)
    lip = h * 0.08 * (1 - p)
    yy = y + h * 0.08 - lip
    look.block(ctx, lambda: C.rrect(ctx, x, y + h * 0.08, w, h * 0.92, h * 0.3), C.mixc(c, s.ink, 0.35), shadow=False)
    face = C.mixc(c, s.ink, 0.14 * p)
    look.block(ctx, lambda: C.rrect(ctx, x, yy, w, h * 0.92, h * 0.3), face, shadow=False)
    on = _on_col(c)
    d = C.clamp(done)
    with C.inside(ctx, x, yy, w, h * 0.92, tag or label, pad=0):
        if d < 0.35:                                       # the label goes, then the tick draws on
            C.group(ctx, lambda: C.text_box(ctx, label, x, yy, w, h * 0.92, h * 0.36, on, 'text'), 1 - d / 0.35)
    if d > 0.35:
        _tick(ctx, x + w / 2, yy + h * 0.46, h * 0.2, on, h * 0.09, C.lin(d, 0.35, 1.0))
    return (x, y, w, h)


def field(ctx, x, y, w, h, label, value, typed=1.0, focus=0.0, t=0.0, secret=False, fill='paper', accent='primary',
          tag=None):
    """A form field: the box h tall at (x, y), its label in small print in the 0.62 h above it, and its value typed in
    letter by letter (typed 0..1) with a caret that blinks (with t) while focus; focus 0..1 lights its border.
    secret shows dots for the letters. Returns its box, the label above included."""
    s = S()
    f = C.clamp(focus)
    C.text_box(ctx, label, x - h * 0.1, y - h * 0.62, w * 0.8, h * 0.58, h * 0.25, _cn('muted'), 'text', align='l', pad=0.4)
    look.block(ctx, lambda: C.rrect(ctx, x, y, w, h, h * 0.22), _cn(fill, 'paper'), shadow=False)
    ctx.new_path(); C.rrect(ctx, x, y, w, h, h * 0.22)
    C.stroke(ctx, C.mixc(C.mixc(s.ink, s.paper, 0.78), _cn(accent, 'primary'), f), h * (0.03 + 0.03 * f))
    n = int(round(len(value) * C.clamp(typed)))
    shown = value[:n]
    size = C.fit_size(value or 'M', w - h * 0.9, h * 0.3, 'text-medium')
    with C.inside(ctx, x, y, w, h, tag or label, pad=0):
        if secret:
            for i in range(n):
                C.circle(ctx, x + h * 0.42 + i * h * 0.3, y + h / 2, h * 0.08, s.ink)
            cx = x + h * 0.3 + n * h * 0.3
        else:
            if shown:
                C.text(ctx, shown, x + h * 0.36, y + h / 2 + size / 2, size, s.ink, 'text-medium', 'l')
            cx = x + h * 0.38 + C.text_w(shown, size, 'text-medium')
        if f > 0.01:
            blink = 1.0 if 0 < typed < 1 else (1.0 if math.cos(t * C.TAU * 1.1) > -0.2 else 0.0)
            C.rect(ctx, cx + h * 0.04, y + h * 0.25, max(1.5, h * 0.04), h * 0.5, C.alpha(_cn(accent, 'primary'), f * blink))
    return (x, y - h * 0.62, w, h * 1.62)


def form(ctx, x, y, w, title, fields, values, filled=None, press=0.0, done=0.0, t=0.0, cta='Continue', secret=(),
         fill='paper', accent='primary', tag='form'):
    """A sign-up card: a title, a field per label in fields, and a button (cta). filled 0..len(fields) types the
    values in one field after the other (the one being typed is lit; None: all filled), press 0..1 pushes the button,
    done 0..1 ticks it. secret: the indices of fields that show dots. Returns {'box', 'fields': [boxes], 'button'}."""
    u = w / 100
    n = len(fields)
    h = u * (43 + 28 * n)
    filled = n if filled is None else filled
    out = {'box': (x, y, w, h), 'fields': []}
    with look.card(ctx, x, y, w, h, fill, u * 5, tag):
        C.text_box(ctx, title, x + u * 5, y + u * 6, w - u * 10, u * 10, u * 4.8, S().ink, 'display', align='l', pad=0.3)
        for i, lab in enumerate(fields):
            fy = y + u * (28 + 28 * i)
            k = C.clamp(filled - i)
            active = 1.0 if (i <= filled < i + 1 and filled < n) else 0.0
            out['fields'].append(field(ctx, x + u * 7, fy, w - u * 14, u * 13, lab, values[i], k, active, t,
                                       i in secret, accent=accent))
        out['button'] = button(ctx, x + u * 7, y + u * (22 + 28 * n), w - u * 14, u * 14, cta, press, done, accent)
    return out


def settings(ctx, x, y, w, rows, on=None, flip=None, flip_k=0.0, title=None, col='secondary', tag='settings'):
    """A settings list: a row per label in rows, each with a coloured icon tile and a switch (on: one 0/1 per row).
    flip: the row whose switch slides over to the other side as flip_k goes 0..1 (its row lights while it moves);
    title: a heading above. Returns {'box', 'rows': [boxes], 'switches': [boxes]}."""
    s = S()
    u = w / 100
    n = len(rows)
    on = list(on) if on is not None else [1 if i % 2 == 0 else 0 for i in range(n)]
    top = u * 14 if title else u * 3
    rh = u * 16
    h = top + n * rh + u * 3
    out = {'box': (x, y, w, h), 'rows': [], 'switches': []}
    tiles = ('primary', 'secondary', 'accent', 'soft', 'muted')
    with look.card(ctx, x, y, w, h, 'paper', u * 5, tag):
        if title:
            C.text_box(ctx, title, x + u * 5, y + u * 4, w - u * 10, u * 9, u * 4.4, s.ink, 'display', align='l', pad=0.3)
        for i, lab in enumerate(rows):
            ry = y + top + i * rh
            v = float(on[i])
            lit = 0.0
            if flip == i:
                v = v + (1 - 2 * v) * C.clamp(flip_k)
                lit = math.sin(math.pi * C.clamp(flip_k))
            if lit > 0.01:
                C.rect(ctx, x + u * 2, ry + u * 1, w - u * 4, rh - u * 2, C.alpha(_cn(col, 'primary'), 0.12 * lit), u * 3)
            if i:
                C.rect(ctx, x + u * 20, ry, w - u * 25, max(1.0, u * 0.25), _hair(0.1))
            tc = _cn(tiles[i % len(tiles)], 'primary')
            ix, iy, iw = x + u * 6, ry + u * 3.5, u * 9
            look.block(ctx, lambda ix=ix, iy=iy: C.rrect(ctx, ix, iy, iw, iw, u * 2.4), tc, shadow=False)
            g = i % 4                                     # a small glyph on the tile: a dot, a ring, two bars, a moon
            gc, cx_, cy_ = _on_col(tc), ix + iw / 2, iy + iw / 2
            if g == 0:
                C.circle(ctx, cx_, cy_, iw * 0.2, gc)
            elif g == 1:
                ctx.new_path(); ctx.arc(cx_, cy_, iw * 0.24, 0, C.TAU); C.stroke(ctx, gc, iw * 0.1)
            elif g == 2:
                for q in (-1, 1):
                    C.rect(ctx, cx_ - iw * 0.25, cy_ + q * iw * 0.12 - iw * 0.05, iw * 0.5, iw * 0.1, gc, iw * 0.05)
            else:
                with C.clip(ctx, lambda cx_=cx_, cy_=cy_: (ctx.rectangle(ix, iy, iw, iw), ctx.new_sub_path(),
                                                             ctx.arc_negative(cx_ + iw * 0.12, cy_ - iw * 0.1, iw * 0.2, C.TAU, 0))):
                    C.circle(ctx, cx_, cy_, iw * 0.26, gc)
            sh = u * 8
            sx = x + w - u * 6 - sh * 1.8
            C.text_box(ctx, lab, x + u * 18, ry, sx - x - u * 20, rh, u * 3.4, s.ink, 'text-medium', align='l', pad=0.3)
            out['rows'].append((x, ry, w, rh))
            out['switches'].append(toggle(ctx, sx, ry + (rh - sh) / 2, sh, v, col))
    return out


def stepper(ctx, x, y, w, steps, at=0.0, col='primary', tag='steps'):
    """A progress stepper: numbered dots joined by a line, each step's label under its dot. at 0..len(steps)-1
    walks along it: the line fills to at, the steps behind turn into ticks, the current dot rings. Returns
    {'box', 'dots': [(cx, cy)]}."""
    s = S()
    u = w / 100
    n = len(steps)
    h = u * 30
    c = _cn(col, 'primary')
    out = {'box': (x, y, w, h), 'dots': []}
    span = (w - u * 22) / max(1, n - 1)
    cy = y + u * 11
    r = u * 4.4
    with look.card(ctx, x, y, w, h, 'paper', u * 5, tag):
        x0 = x + u * 11
        C.rect(ctx, x0, cy - u * 0.6, span * (n - 1), u * 1.2, _hair(0.12), u * 0.6)
        C.rect(ctx, x0, cy - u * 0.6, span * C.clamp(at, 0, n - 1), u * 1.2, c, u * 0.6)
        for i, lab in enumerate(steps):
            cx = x0 + span * i
            out['dots'].append((cx, cy))
            past = C.clamp(at - i + 1) if i > 0 else 1.0       # how far the line has reached this dot
            done = C.clamp((at - i) * 2)                         # ticked once the walk is half way to the next
            cur = C.clamp(1 - abs(at - i) * 2)
            if cur > 0.01:
                C.circle(ctx, cx, cy, r * (1.2 + 0.35 * cur), C.alpha(c, 0.18 * cur))
            fillc = C.mixc(s.paper, c, C.clamp(past))
            look.block(ctx, lambda cx=cx: ctx.arc(cx, cy, r, 0, C.TAU), fillc, shadow=False)
            if past < 0.99:
                ctx.new_path(); ctx.arc(cx, cy, r, 0, C.TAU); C.stroke(ctx, C.mixc(_hair(0.25), c, past), u * 0.5)
            nc = C.mixc(_cn('muted'), _on_col(c), C.clamp(past))
            if done < 1:
                C.group(ctx, lambda cx=cx, nc=nc: C.text_mid(ctx, str(i + 1), cx, cy, r * 0.8, nc, 'text'), 1 - done)
            if done > 0:
                _tick(ctx, cx, cy, r * 0.42, _on_col(c), u * 0.9, done)
            lw_ = min(span, u * 30) * 0.96
            C.text_box(ctx, lab, cx - lw_ / 2, y + u * 17.5, lw_, u * 8, u * 2.8,
                       s.ink if past > 0.5 else _cn('muted'), 'text-medium', pad=0.2)
    return out


def calendar(ctx, x, y, w, title, first=0, days=30, today=None, marks=None, pick=None, pick_k=1.0, heads='MTWTFSS',
             col='primary', tag='calendar'):
    """A month: its title (the film's words) between two arrows, a row of weekday letters (heads) and the days in a
    grid that starts on column `first`. today rings a day, marks {day: colour name} dots days, pick fills a day with a
    circle that grows with pick_k 0..1. Returns {'box', 'days': {day: (cx, cy)}, 'cell'}."""
    s = S()
    u = w / 100
    c = _cn(col, 'primary')
    cw = (w - u * 8) / 7
    rows = (first + days + 6) // 7
    gy = y + u * 25
    h = gy - y + rows * cw * 0.86 + u * 4
    out = {'box': (x, y, w, h), 'days': {}, 'cell': cw}
    marks = marks or {}
    with look.card(ctx, x, y, w, h, 'paper', u * 5, tag):
        C.text_box(ctx, title, x + u * 16, y + u * 3, w - u * 32, u * 12, u * 4.6, s.ink, 'display', pad=0.3)
        for q in (-1, 1):                                  # the month arrows
            ax, ay = x + w / 2 + q * (w / 2 - u * 9), y + u * 9
            ctx.new_path(); ctx.move_to(ax - q * u * 1.2, ay - u * 2.2); ctx.line_to(ax + q * u * 1.2, ay); ctx.line_to(ax - q * u * 1.2, ay + u * 2.2)
            ctx.set_line_join(1); C.stroke(ctx, _cn('muted'), u * 0.9)
        for j in range(7):
            C.text_box(ctx, heads[j % len(heads)], x + u * 4 + j * cw, y + u * 15, cw, u * 7, u * 2.6, _cn('muted'), 'text', pad=0.2)
        C.rect(ctx, x + u * 5, gy - u * 1.5, w - u * 10, max(1.0, u * 0.25), _hair(0.1))
        for d in range(1, days + 1):
            i = first + d - 1
            cx = x + u * 4 + (i % 7 + 0.5) * cw
            cy = gy + (i // 7 + 0.5) * cw * 0.86
            out['days'][d] = (cx, cy)
            r = cw * 0.36
            txt = s.ink
            if pick == d and pick_k > 0:
                e = C.out_back(C.clamp(pick_k))
                look.block(ctx, lambda cx=cx, cy=cy, e=e: ctx.arc(cx, cy, r * e, 0, C.TAU), c, shadow=False)
                txt = C.mixc(s.ink, _on_col(c), C.clamp(pick_k * 2))
            if today == d:
                ctx.new_path(); ctx.arc(cx, cy, r, 0, C.TAU); C.stroke(ctx, c, u * 0.6)
                if not (pick == d and pick_k > 0.5):
                    txt = c
            if d in marks:
                C.circle(ctx, cx, cy + r * 0.62, u * 0.8, _cn(marks[d], 'accent'))
            C.text_mid(ctx, str(d), cx, cy - (r * 0.08 if d in marks else 0), cw * 0.2, txt, 'text-medium')
    return out


def _street_map(ctx, x, y, w, h, seed=3):
    """a little street map in the box: blocks, streets, a park and a river, laid out by the seed"""
    s = S()
    base = C.mixc(s.paper, _cn('bg', 'paper'), 0.7)
    C.rect(ctx, x, y, w, h, base)
    gap = w * 0.035
    cols = [x + w * f for f in (0.0, 0.22, 0.47, 0.71, 1.0)]
    rws = [y + h * f for f in (0.0, 0.36, 0.68, 1.0)]
    for i in range(4):
        for j in range(3):
            bx, by = cols[i] + gap, rws[j] + gap
            bw, bh = cols[i + 1] - cols[i] - 2 * gap, rws[j + 1] - rws[j] - 2 * gap
            k = (i * 7 + j * 3 + seed) % 5
            if k == 1:                                    # a park block
                C.rect(ctx, bx, by, bw, bh, C.mixc(base, _cn('secondary', 'primary'), 0.35), gap * 0.6)
                for q in range(3):
                    C.circle(ctx, bx + bw * (0.25 + 0.25 * q), by + bh * (0.4 + 0.2 * (q % 2)), min(bw, bh) * 0.12,
                             C.mixc(base, _cn('secondary', 'primary'), 0.55))
            else:
                C.rect(ctx, bx, by, bw, bh, C.mixc(base, s.ink, 0.05 + 0.02 * k), gap * 0.6)
    ctx.new_path()                                        # the river, a soft band across a corner
    ctx.move_to(x + w * 0.55, y + h); ctx.curve_to(x + w * 0.7, y + h * 0.7, x + w * 0.82, y + h * 0.75, x + w, y + h * 0.48)
    ctx.line_to(x + w, y + h * 0.66); ctx.curve_to(x + w * 0.86, y + h * 0.9, x + w * 0.76, y + h * 0.86, x + w * 0.68, y + h)
    ctx.close_path(); C.fill(ctx, C.mixc(base, _cn('primary'), 0.3))
    C.line(ctx, [(x, y + h * 0.36), (x + w, y + h * 0.36)], C.alpha(s.paper, 0.9), gap * 1.6)   # the main road
    C.line(ctx, [(x + w * 0.47, y), (x + w * 0.47, y + h)], C.alpha(s.paper, 0.9), gap * 1.6)


def map_card(ctx, x, y, w, title, line, drop=1.0, t=0.0, seed=3, col='primary', tag='place'):
    """A place card: a little street map (blocks, a park, a river) with a pin that drops in and bounces (drop 0..1)
    and then pulses (t), and under it the place's name, a line (an address, a time) and a round go button.
    Returns {'box', 'pin': (x, y) the point it marks, 'map': box, 'go': (cx, cy, r)}."""
    s = S()
    u = w / 100
    c = _cn(col, 'primary')
    mh = u * 52
    h = mh + u * 28
    px, py = x + w * 0.47, y + mh * 0.36 + u * 6
    out = {'box': (x, y, w, h), 'pin': (px, py), 'map': (x, y, w, mh)}
    with look.card(ctx, x, y, w, h, 'paper', u * 5, tag):
        with C.clip(ctx, lambda: C.rrect(ctx, x, y, w, h, u * 5)):
            _street_map(ctx, x, y, w, mh, seed)
            C.rect(ctx, x, y + mh - max(1.0, u * 0.3), w, max(1.0, u * 0.3), _hair(0.12))
            d = C.clamp(drop)
            if d > 0:
                fall = C.clamp(d / 0.55)
                hop = 0.0 if d < 0.55 else math.sin(math.pi * C.clamp((d - 0.55) / 0.45)) * 0.18 * (1 - d) / 0.45 * 2.2
                lift = (1 - fall * fall) * u * 34 + hop * u * 10
                if d >= 0.999:                             # the place pulses once it has landed
                    ph = (t * 0.7) % 1.0
                    ctx.new_path(); ctx.save(); ctx.translate(px, py); ctx.scale(1, 0.42)
                    ctx.arc(0, 0, u * (3 + 12 * ph), 0, C.TAU); ctx.restore()
                    C.stroke(ctx, C.alpha(c, 0.6 * (1 - ph)), u * 0.8)
                sh = 1 - lift / (u * 40)
                ctx.new_path(); ctx.save(); ctx.translate(px, py); ctx.scale(1, 0.4); ctx.arc(0, 0, u * 3.2 * sh, 0, C.TAU); ctx.restore()
                C.fill(ctx, C.alpha(s.ink, 0.25 * sh))
                C.group(ctx, lambda: _pin(ctx, px, py - lift, u * 13, c), min(1.0, d * 6))
        C.text_box(ctx, title, x + u * 5, y + mh + u * 4, w - u * 30, u * 10, u * 4.4, s.ink, 'display', align='l', pad=0.3)
        C.text_box(ctx, line, x + u * 5, y + mh + u * 14, w - u * 30, u * 8, u * 3, _cn('muted'), 'text-medium', align='l', pad=0.3)
        gx, gy, gr = x + w - u * 13, y + mh + u * 14, u * 7.5
        look.block(ctx, lambda: ctx.arc(gx, gy, gr, 0, C.TAU), c, shadow=False)
        a = _on_col(c)
        ctx.new_path(); ctx.move_to(gx - gr * 0.42, gy + gr * 0.05); ctx.line_to(gx + gr * 0.42, gy - gr * 0.38)
        ctx.line_to(gx + gr * 0.08, gy + gr * 0.42); ctx.line_to(gx, gy + gr * 0.06); ctx.close_path(); C.fill(ctx, a)
        out['go'] = (gx, gy, gr)
    return out


def _pin(ctx, x, y, h, col):
    """a map pin h tall with its point at (x, y)"""
    s = S()
    r = h * 0.36
    cy = y - h + r
    def path():
        ctx.new_path(); ctx.move_to(x, y)
        ctx.curve_to(x - r * 0.35, y - h * 0.3, x - r, cy + r * 0.6, x - r, cy)
        ctx.arc(x, cy, r, math.pi, 2 * math.pi)
        ctx.curve_to(x + r, cy + r * 0.6, x + r * 0.35, y - h * 0.3, x, y)
        ctx.close_path()
    look.block(ctx, path, col, shadow=False)
    C.circle(ctx, x, cy, r * 0.42, s.paper)


def player(ctx, x, y, w, title, artist, pos=0.35, playing=1.0, t=0.0, length=214, col='primary', tag='player'):
    """A music player bar: cover art (shapes in the brand's colours), the title and the artist, previous / play-pause
    / next, and a seek bar at pos 0..1 with the times (length in seconds). playing 0..1 turns the play triangle into
    the pause bars and sets the level bars on the cover dancing with t. Returns {'box', 'play': (cx, cy, r), 'seek'}."""
    s = S()
    u = w / 100
    c = _cn(col, 'primary')
    h = u * 31
    out = {'box': (x, y, w, h)}
    with look.card(ctx, x, y, w, h, 'paper', u * 5, tag):
        cx0, cy0, cs = x + u * 4, y + u * 4, u * 23
        with C.clip(ctx, lambda: C.rrect(ctx, cx0, cy0, cs, cs, u * 3)):
            C.rect(ctx, cx0, cy0, cs, cs, _cn('soft', 'secondary'))
            C.circle(ctx, cx0 + cs * 0.7, cy0 + cs * 0.32, cs * 0.26, _cn('accent'))
            ctx.new_path(); ctx.move_to(cx0, cy0 + cs * 0.75)
            ctx.curve_to(cx0 + cs * 0.3, cy0 + cs * 0.55, cx0 + cs * 0.6, cy0 + cs * 0.9, cx0 + cs, cy0 + cs * 0.62)
            ctx.line_to(cx0 + cs, cy0 + cs); ctx.line_to(cx0, cy0 + cs); ctx.close_path(); C.fill(ctx, c)
            pl = C.clamp(playing)
            for i in range(4):                             # level bars, dancing while it plays
                lv = 0.25 + 0.75 * pl * (0.5 + 0.5 * math.sin(t * (7 + i * 2.3) + i * 1.7)) ** 2
                bh = cs * 0.34 * lv
                C.rect(ctx, cx0 + cs * (0.1 + i * 0.1), cy0 + cs * 0.92 - bh, cs * 0.06, bh, C.alpha(s.paper, 0.9), cs * 0.02)
        tx = x + u * 31
        C.text_box(ctx, title, tx, y + u * 3.5, u * 38, u * 9, u * 4, s.ink, 'text', align='l', pad=0.25)
        C.text_box(ctx, artist, tx, y + u * 12, u * 38, u * 7, u * 3, _cn('muted'), 'text-medium', align='l', pad=0.25)
        py_ = y + u * 11.5
        pr = u * 6.5
        px_ = x + u * 84
        for q in (-1, 1):                                  # previous and next: a bar and a triangle
            bx = px_ + q * u * 11
            ctx.new_path(); ctx.move_to(bx - q * u * 1.6, py_ - u * 2.2); ctx.line_to(bx + q * u * 1.6, py_); ctx.line_to(bx - q * u * 1.6, py_ + u * 2.2)
            ctx.close_path(); C.fill(ctx, s.ink)
            C.rect(ctx, bx + q * u * 1.6 - u * 0.4 * (q + 1), py_ - u * 2.2, u * 0.8, u * 4.4, s.ink)
        look.block(ctx, lambda: ctx.arc(px_, py_, pr, 0, C.TAU), c, shadow=False)
        a = _on_col(c)
        C.group(ctx, lambda: (C.rect(ctx, px_ - pr * 0.34, py_ - pr * 0.36, pr * 0.22, pr * 0.72, a, pr * 0.05),
                              C.rect(ctx, px_ + pr * 0.12, py_ - pr * 0.36, pr * 0.22, pr * 0.72, a, pr * 0.05)), pl)
        C.group(ctx, lambda: (C.poly(ctx, [(px_ - pr * 0.25, py_ - pr * 0.42), (px_ + pr * 0.45, py_), (px_ - pr * 0.25, py_ + pr * 0.42)]),
                              C.fill(ctx, a)), 1 - pl)
        out['play'] = (px_, py_, pr)
        sy_ = y + u * 22
        sx0, sw = tx, w - u * 35
        C.rect(ctx, sx0, sy_ - u * 0.5, sw, u * 1, _hair(0.12), u * 0.5)
        p = C.clamp(pos)
        C.rect(ctx, sx0, sy_ - u * 0.5, sw * p, u * 1, c, u * 0.5)
        C.circle(ctx, sx0 + sw * p, sy_, u * 1.5, c)
        out['seek'] = (sx0, sy_ - u * 1.5, sw, u * 3)
        tm = lambda v: f'{int(v) // 60}:{int(v) % 60:02d}'
        C.text_box(ctx, tm(length * p), sx0 - u * 0.6, y + u * 24, u * 14, u * 5, u * 2.2, _cn('muted'), 'mono', align='l', pad=0.15)
        C.text_box(ctx, tm(length), sx0 + sw - u * 13.4, y + u * 24, u * 14, u * 5, u * 2.2, _cn('muted'), 'mono', align='r', pad=0.15)
    return out


def call_tile(ctx, x, y, w, h, name, speaking=0.0, muted=False, t=0.0, cam=True, shirt='secondary', hair=None,
              room='soft', col='secondary', avatar=None, tag=None):
    """A video call tile: a person from the chest up in front of a soft wall (or avatar(ctx, cx, cy, r) there), their
    name in a pill at the bottom left and a mic badge at the bottom right (struck through when muted). speaking 0..1
    rings the tile in col and sets the badge's level moving with t; cam False shows their initial on a disc.
    Returns {'box', 'face': (cx, cy, r)}."""
    s = S()
    from .scenes import tone
    u = w / 100
    r = min(w, h) * 0.17
    fx, fy = x + w / 2, y + h * 0.47
    out = {'box': (x, y, w, h), 'face': (fx, fy, r)}
    rr = u * 4
    look.block(ctx, lambda: C.rrect(ctx, x, y, w, h, rr), C.mixc(_cn(room, 'paper'), s.ink, 0.12), shadow=False)
    C.log_box(ctx, x, y, w, h, tag or name)
    with C.inside(ctx, x, y, w, h, tag or name, pad=0):
        with C.clip(ctx, lambda: C.rrect(ctx, x, y, w, h, rr)):
            wall = C.mixc(_cn(room, 'paper'), s.paper, 0.25)
            ctx.rectangle(x, y, w, h)
            ctx.set_source(C.lgrad(x, y, x + w, y + h, [(0, wall), (1, C.mixc(wall, s.ink, 0.12))])); ctx.fill()
            C.rect(ctx, x + w * 0.08, y + h * 0.12, w * 0.22, h * 0.3, C.mixc(wall, s.paper, 0.5), u * 1)      # a frame on the wall
            C.rect(ctx, x + w * 0.1, y + h * 0.15, w * 0.18, h * 0.24, C.mixc(wall, _cn('accent'), 0.35), u * 0.6)
            C.rect(ctx, x + w * 0.72, y + h * 0.62, w * 0.3, h * 0.04, C.mixc(wall, s.ink, 0.2))                # a shelf
            C.circle(ctx, x + w * 0.82, y + h * 0.55, h * 0.07, C.mixc(_cn('secondary', 'primary'), wall, 0.2))
            if avatar:
                avatar(ctx, fx, fy, r)
            elif cam:
                sk = tone('skin')
                hc = s.col(hair) if hair else C.mixc(s.ink, tone('wood'), 0.35)
                sc_ = _cn(shirt, 'primary')
                bob = math.sin(t * 2.1) * r * 0.03 * (0.4 + speaking)
                look.block(ctx, lambda: (ctx.move_to(fx - r * 2.1, y + h), ctx.curve_to(fx - r * 2.0, fy + r * 1.5, fx - r * 1.2, fy + r * 1.25, fx, fy + r * 1.25),
                                         ctx.curve_to(fx + r * 1.2, fy + r * 1.25, fx + r * 2.0, fy + r * 1.5, fx + r * 2.1, y + h), ctx.close_path()), sc_, shadow=False)
                C.rect(ctx, fx - r * 0.3, fy + r * 0.6 + bob, r * 0.6, r * 0.7, C.mixc(sk, s.ink, 0.15))
                look.block(ctx, lambda: (ctx.save(), ctx.translate(fx, fy + bob), ctx.scale(0.86, 1), ctx.arc(0, 0, r, 0, C.TAU), ctx.restore()), sk, shadow=False)
                look.block(ctx, lambda: (ctx.save(), ctx.translate(fx, fy + bob), ctx.scale(0.9, 1),
                                         ctx.arc(0, -r * 0.05, r * 1.04, math.pi * 1.02, math.pi * 1.98),
                                         ctx.curve_to(r * 0.7, -r * 0.55, -r * 0.2, -r * 0.62, -r * 0.98, -r * 0.1), ctx.restore()), hc, shadow=False)
                for q in (-1, 1):
                    C.circle(ctx, fx + q * r * 0.3, fy + bob + r * 0.05, r * 0.07, s.ink)
                m = 0.25 + 0.75 * speaking * abs(math.sin(t * 9.0)) if speaking > 0.01 else 0.0
                ctx.new_path(); ctx.save(); ctx.translate(fx, fy + bob + r * 0.42); ctx.scale(1, 0.25 + m)
                ctx.arc(0, 0, r * 0.18, 0, math.pi); ctx.restore(); C.stroke(ctx, C.mixc(sk, s.ink, 0.55), r * 0.06)
            else:
                C.rect(ctx, x, y, w, h, C.mixc(s.ink, _cn(room, 'paper'), 0.15))
                look.block(ctx, lambda: ctx.arc(fx, fy, r * 1.1, 0, C.TAU), _cn(shirt, 'primary'), shadow=False)
                C.text_mid(ctx, name[:1].upper(), fx, fy, r * 0.9, _on_col(_cn(shirt, 'primary')), 'display')
        pw, ph = C.pill_size(name, u * 4.2, 'text')
        ph = max(ph, u * 8)
        nx, ny = x + u * 4, y + h - u * 4 - ph
        look.block(ctx, lambda: C.rrect(ctx, nx, ny, pw, ph, ph / 2), C.alpha(s.ink, 0.6), shadow=False, outline=False)
        with C.inside(ctx, nx, ny, pw, ph, name, pad=0):
            C.text_box(ctx, name, nx, ny, pw, ph, u * 4.2, s.paper, 'text')
        mr = ph / 2
        mx, my = x + w - u * 4 - mr, ny + mr
        look.block(ctx, lambda: ctx.arc(mx, my, mr, 0, C.TAU), _cn('alarm', 'primary') if muted else C.alpha(s.ink, 0.6), shadow=False, outline=False)
        C.rect(ctx, mx - mr * 0.18, my - mr * 0.5, mr * 0.36, mr * 0.66, s.paper, mr * 0.18)      # the mic
        ctx.new_path(); ctx.arc_negative(mx, my - mr * 0.12, mr * 0.34, math.pi, 0); C.stroke(ctx, s.paper, mr * 0.09)
        C.line(ctx, [(mx, my + mr * 0.22), (mx, my + mr * 0.45)], s.paper, mr * 0.09)
        if muted:
            C.line(ctx, [(mx - mr * 0.5, my - mr * 0.5), (mx + mr * 0.5, my + mr * 0.5)], s.paper, mr * 0.12)
        elif speaking > 0.01:
            lv = 0.3 + 0.7 * abs(math.sin(t * 8.3))
            C.rect(ctx, mx - mr * 0.18, my - mr * 0.5 + mr * 0.66 * (1 - lv * speaking), mr * 0.36, mr * 0.66 * lv * speaking, _cn(col, 'secondary'), mr * 0.18)
    if speaking > 0.01:
        pulse = 0.75 + 0.25 * math.sin(t * 6.0)
        ctx.new_path(); C.rrect(ctx, x + u * 0.6, y + u * 0.6, w - u * 1.2, h - u * 1.2, rr)
        C.stroke(ctx, C.alpha(_cn(col, 'secondary'), speaking * pulse), u * 1.2)
    return out


def _note_card(ctx, x, y, w, title, line, col, when, tag):
    """one notification card at (x, y), w wide (u = w / 100, 22 u tall): an app tile, a title, a line and a time"""
    s = S()
    u = w / 100
    h = u * 22
    with look.card(ctx, x, y, w, h, 'paper', u * 5, tag):
        tc = _cn(col, 'primary')
        look.block(ctx, lambda: C.rrect(ctx, x + u * 5, y + u * 5, u * 12, u * 12, u * 3.2), tc, shadow=False)
        C.circle(ctx, x + u * 11, y + u * 11, u * 2.4, _on_col(tc))
        C.text_box(ctx, title, x + u * 21, y + u * 3.5, w - u * 40, u * 8, u * 3.6, s.ink, 'text', align='l', pad=0.25)
        C.text_box(ctx, line, x + u * 21, y + u * 11.5, w - u * 26, u * 7, u * 3, _cn('muted'), 'text-medium', align='l', pad=0.25)
        if when:
            C.text_box(ctx, when, x + w - u * 18, y + u * 3.5, u * 14, u * 8, u * 2.6, _cn('muted'), 'text-medium', align='r', pad=0.25)
    return (x, y, w, h)


def notifications(ctx, x, y, w, items, k=None, stack=3, when='now', tag='notifications'):
    """A stack of notifications, newest on top: items [(title, line, colour name)], oldest first. k 0..len(items)
    brings them in one at a time (the older ones step down to make room, then the new one grows in at the top); past `stack`
    the older ones tuck in behind the last, narrower, as a pile. Returns {'box', 'cards': [boxes], newest first}."""
    s = S()
    u = w / 100
    n = len(items)
    k = n if k is None else max(0.0, min(float(k), n))
    ch, gap = u * 22, u * 3
    h = stack * (ch + gap) + u * 6
    out = {'box': (x, y, w, h), 'cards': []}
    C.log_box(ctx, x, y, w, h, tag)
    full = int(math.floor(k + 1e-9))
    f = k - full
    shown = [(i, items[i]) for i in range(min(n, full + (1 if f > 0.001 else 0)))]
    shown.reverse()                                         # newest first
    e = C.out_cubic(C.clamp(f / 0.6)) if f > 0.001 else 1.0     # the older ones make room first,
    e2 = C.clamp((f - 0.6) / 0.4) if f > 0.001 else 1.0          # then the new one comes in
    with C.inside(ctx, x, y, w, h, tag, pad=0):
        for j, (i, (title, line, col)) in reversed(list(enumerate(shown))):
            slot = j - (1 - e) if (f > 0.001) else j      # the older ones slide down one slot as the new one comes
            if f > 0.001 and j == 0:
                slot = 0
            if slot > stack - 1:                            # the pile behind the last one
                deep = min(slot - (stack - 1), 2.0)
                py = y + (stack - 1) * (ch + gap) + deep * u * 4
                inset = deep * u * 5
                C.group(ctx, lambda py=py, inset=inset: look.block(ctx, lambda: C.rrect(ctx, x + inset, py, w - 2 * inset, ch, u * 5),
                                                                    C.mixc(s.paper, s.ink, 0.06 * deep), shadow=False), max(0.0, 1 - (deep - 1.0)) if deep > 1 else 1.0)
                continue
            py = y + slot * (ch + gap)
            if f > 0.001 and j == 0:
                if e2 <= 0:
                    continue
                a = C.clamp(e2 * 2.5)
                sc = 0.9 + 0.1 * C.out_back(e2)
                with C.at(ctx, x + w / 2, py + ch / 2, scale=sc):
                    with C.at(ctx, -(x + w / 2), -(py + ch / 2)):
                        C.group(ctx, lambda py=py, title=title, line=line, col=col: _note_card(ctx, x, py, w, title, line, col, when, title), a)
                out['cards'].insert(0, (x, py, w, ch))
            else:
                _note_card(ctx, x, py, w, title, line, col, when if j == 0 else None, title)
                out['cards'].insert(0, (x, py, w, ch))
    out['cards'] = sorted(out['cards'], key=lambda b: b[1])
    return out


def search_results(ctx, x, y, w, query, results, typed=1.0, shown=None, pick=None, t=0.0, col='primary',
                   mark='accent', tag='search'):
    """A search panel: a field where the query types in (typed 0..1, its caret blinking with t), then the results
    dropping in under it one by one (shown 0..len(results)): a thumbnail, the title with the query marked in it, and
    a line. results: [(title, line)] or [(title, line, colour name)]; pick lights a row. Returns {'box', 'field',
    'rows': [boxes]}."""
    s = S()
    u = w / 100
    n = len(results)
    shown = n if shown is None else shown
    rh = u * 17
    h = u * 26 + n * rh + u * 3
    out = {'box': (x, y, w, h), 'rows': []}
    with look.card(ctx, x, y, w, h, 'paper', u * 5, tag):
        fx, fy, fw, fh = x + u * 5, y + u * 5, w - u * 10, u * 14
        look.block(ctx, lambda: C.rrect(ctx, fx, fy, fw, fh, fh / 2), C.mixc(s.paper, s.ink, 0.05), shadow=False)
        out['field'] = (fx, fy, fw, fh)
        mx, my, mr = fx + fh * 0.5, fy + fh * 0.46, fh * 0.17
        ctx.new_path(); ctx.arc(mx, my, mr, 0, C.TAU); C.stroke(ctx, _cn('muted'), fh * 0.07)
        C.line(ctx, [(mx + mr * 0.7, my + mr * 0.7), (mx + mr * 1.5, my + mr * 1.5)], _cn('muted'), fh * 0.07)
        nn = int(round(len(query) * C.clamp(typed)))
        size = C.fit_size(query or 'M', fw - fh * 1.6, fh * 0.3, 'text-medium')
        with C.inside(ctx, fx, fy, fw, fh, 'query', pad=0):
            if nn:
                C.text(ctx, query[:nn], fx + fh * 0.95, fy + fh / 2 + size / 2, size, s.ink, 'text-medium', 'l')
            cx = fx + fh * 0.98 + C.text_w(query[:nn], size, 'text-medium')
            blink = 1.0 if 0 < typed < 1 else (1.0 if math.cos(t * C.TAU * 1.1) > -0.2 else 0.0)
            C.rect(ctx, cx, fy + fh * 0.25, max(1.5, fh * 0.04), fh * 0.5, C.alpha(_cn(col, 'primary'), blink))
        thumbs = ('primary', 'secondary', 'accent', 'soft')
        for i, row in enumerate(results):
            a = C.clamp(shown - i)
            if a <= 0:
                continue
            title, line = row[0], row[1]
            tc = _cn(row[2] if len(row) > 2 else thumbs[i % len(thumbs)], 'primary')
            ry = y + u * 24 + i * rh - (1 - C.out_cubic(a)) * u * 5
            out['rows'].append((x + u * 3, ry, w - u * 6, rh))
            def row_(ry=ry, title=title, line=line, tc=tc, i=i):
                if pick == i:
                    C.rect(ctx, x + u * 3, ry + u * 1, w - u * 6, rh - u * 2, C.alpha(_cn(col, 'primary'), 0.1), u * 3)
                if i:
                    C.rect(ctx, x + u * 22, ry, w - u * 27, max(1.0, u * 0.25), _hair(0.08))
                look.block(ctx, lambda: C.rrect(ctx, x + u * 6, ry + u * 3, u * 11, u * 11, u * 2.6), tc, shadow=False)
                C.circle(ctx, x + u * 11.5, ry + u * 8.5, u * 2.2, C.alpha(_on_col(tc), 0.8))
                tsz = C.fit_size(title, w - u * 30, u * 3.4, 'text')
                tx, ty = x + u * 21, ry + u * 3.6 + tsz
                at = title.lower().find(query.lower()) if query else -1
                if at >= 0:                                 # the query marked in the title, like a highlighter
                    x0 = tx + C.text_w(title[:at], tsz, 'text')
                    mw = C.text_w(title[at:at + len(query)], tsz, 'text')
                    C.rect(ctx, x0 - tsz * 0.12, ty - tsz * 1.25, mw + tsz * 0.24, tsz * 1.55, C.alpha(_cn(mark, 'accent'), 0.45), tsz * 0.2)
                C.text(ctx, title, tx, ty, tsz, s.ink, 'text', 'l')
                C.text_box(ctx, line, tx - u * 0.6, ry + u * 10.4, w - u * 28, u * 5.6, u * 2.6, _cn('muted'), 'text-medium', align='l', pad=0.2)
            C.group(ctx, row_, min(1.0, a * 2))
    return out


def checkout(ctx, x, y, w, title, rows, extra=(), unit='$', k=1.0, cta='Pay', press=0.0, done=0.0, col='primary',
             tag='checkout', words=('Qty', 'Total')):
    """An order summary: the title, a row per item [(name, qty, price each)] with a thumbnail, then extra lines
    [(label, amount)] (delivery, a discount), a rule and the total, and the pay button (cta). k 0..1 lists the rows
    in and counts the total up; press 0..1 pushes the button, done 0..1 ticks it. words: the card's own two words, for
    a film in another language ('Qtd', 'Total'). Returns {'box', 'total', 'button'}."""
    s = S()
    u = w / 100
    n, m = len(rows), len(extra)
    ih, eh = u * 16, u * 9
    h = u * 18 + n * ih + u * 4 + m * eh + u * 18 + u * 20
    total = sum(q * p for _, q, p in rows) + sum(a for _, a in extra)
    out = {'box': (x, y, w, h)}
    thumbs = ('soft', 'accent', 'secondary', 'primary')
    with look.card(ctx, x, y, w, h, 'paper', u * 5, tag):
        C.text_box(ctx, title, x + u * 5, y + u * 5, w - u * 10, u * 10, u * 4.6, s.ink, 'display', align='l', pad=0.3)
        yy = y + u * 18
        for i, (name, q, p) in enumerate(rows):
            a = C.clamp(k * (n + 2) - i)
            def row_(yy=yy, name=name, q=q, p=p, i=i):
                tc = _cn(thumbs[i % len(thumbs)], 'primary')
                look.block(ctx, lambda: C.rrect(ctx, x + u * 5, yy + u * 2.5, u * 11, u * 11, u * 2.6), tc, shadow=False)
                C.text_box(ctx, name, x + u * 19, yy + u * 1.5, w - u * 50, u * 7.5, u * 3.2, s.ink, 'text', align='l', pad=0.2)
                C.text_box(ctx, f'{words[0]} {q}', x + u * 19, yy + u * 8.5, u * 20, u * 6, u * 2.5, _cn('muted'), 'text-medium', align='l', pad=0.2)
                C.text_box(ctx, money(q * p, unit), x + w - u * 33, yy + u * 1.5, u * 28, u * 7.5, u * 3.2, s.ink, 'text', align='r', pad=0.2)
            C.group(ctx, row_, a)
            yy += ih
        C.rect(ctx, x + u * 5, yy + u * 1.5, w - u * 10, max(1.0, u * 0.25), _hair(0.12))
        yy += u * 4
        for j, (lab, amt) in enumerate(extra):
            a = C.clamp(k * (n + 2) - n - 0.5 * j)
            C.group(ctx, lambda yy=yy, lab=lab, amt=amt: (
                C.text_box(ctx, lab, x + u * 5, yy, w * 0.5, eh, u * 2.8, _cn('muted'), 'text-medium', align='l', pad=0.25),
                C.text_box(ctx, money(amt, unit), x + w - u * 35, yy, u * 30, eh, u * 2.8,
                           _cn('secondary', 'ink') if amt < 0 else s.ink, 'text-medium', align='r', pad=0.25)), a)
            yy += eh
        C.rect(ctx, x + u * 5, yy + u * 1.5, w - u * 10, max(1.0, u * 0.4), _hair(0.5))
        tk = C.out_cubic(C.lin(k, 0.55, 1.0))
        C.text_box(ctx, words[1], x + u * 5, yy + u * 3, w * 0.4, u * 13, u * 3.6, s.ink, 'text', align='l', pad=0.25)
        C.text_box(ctx, money(total * tk, unit), x + w - u * 50, yy + u * 3, u * 45, u * 13, u * 5, s.ink, 'display', align='r', pad=0.25)
        out['total'] = (x + w - u * 50, yy + u * 3, u * 45, u * 13)
        out['button'] = button(ctx, x + u * 5, yy + u * 18, w - u * 10, u * 14, cta, press, done, col)
    return out


def skeleton(ctx, x, y, w, rows=3, t=0.0, loaded=0.0, content=None, tag='loading'):
    """A loading placeholder card: rows of grey blocks (a disc and two bars of text) with a shimmer that sweeps across
    with t; loaded 0..1 fades the blocks out and content(ctx, x, y, w, h) in (the real card, drawn by the film).
    Returns its box."""
    s = S()
    u = w / 100
    rh = u * 20
    h = rows * rh + u * 6
    L = C.clamp(loaded)
    base = C.mixc(s.paper, s.ink, 0.08)
    look.block(ctx, lambda: C.rrect(ctx, x, y, w, h, u * 5), s.paper, shadow=False)
    C.log_box(ctx, x, y, w, h, tag)
    def blocks():
        for i in range(rows):
            ry = y + u * 3 + i * rh
            ctx.new_sub_path(); ctx.arc(x + u * 13, ry + rh / 2, u * 7, 0, C.TAU)
            for b, (bw, by) in enumerate(((0.62 - 0.12 * (i % 2), 0.3), (0.42 + 0.1 * (i % 3) / 2, 0.58))):
                C.rrect(ctx, x + u * 25, ry + rh * by - u * 1.8, (w - u * 30) * bw, u * 3.6, u * 1.8)
    def sk():
        ctx.new_path(); blocks(); C.fill(ctx, base)
        with C.clip(ctx, lambda: (ctx.new_path(), blocks())):
            ph = ((t * 0.8) % 1.0) * 1.6 - 0.3                # the sweep, a soft light band moving right
            sx = x + w * ph
            ctx.rectangle(x, y, w, h)
            ctx.set_source(C.lgrad(sx - w * 0.2, y, sx + w * 0.2, y, [(0, C.alpha(s.paper, 0)), (0.5, C.alpha(s.paper, 0.75)), (1, C.alpha(s.paper, 0))]))
            ctx.fill()
    C.group(ctx, sk, (1 - L) ** 2)
    if content and L > 0:
        C.group(ctx, lambda: content(ctx, x, y, w, h), L)
    return (x, y, w, h)


# ---------- the app-screen pieces as a table: the sheets and the check ----------
def _feed(ctx, x, y, w, h):
    """the loaded card a skeleton turns into, for the sheets: three people and a line each"""
    s = S()
    u = w / 100
    rh = (h - u * 6) / 3
    with C.inside(ctx, x, y, w, h, 'feed', pad=0):
        for i, (nm, msg, c) in enumerate((('Alex', 'Shared a new photo', 'primary'), ('Rui', 'Liked your post', 'secondary'),
                                          ('Mia', 'Started following you', 'accent'))):
            ry = y + u * 3 + i * rh
            look.block(ctx, lambda ry=ry, c=c: ctx.arc(x + u * 13, ry + rh / 2, u * 7, 0, C.TAU), c, shadow=False)
            C.text_box(ctx, nm, x + u * 24, ry + rh * 0.12, w * 0.5, rh * 0.42, u * 3.4, s.ink, 'text', align='l', pad=0.2)
            C.text_box(ctx, msg, x + u * 24, ry + rh * 0.5, w - u * 30, rh * 0.38, u * 2.8, _cn('muted'), 'text-medium', align='l', pad=0.2)


_SETTINGS = ('Notifications', 'Dark mode', 'Location', 'Sounds', 'Auto-update')
_NOTES = [('Package on its way', 'Arrives tomorrow before noon', 'secondary'), ('New message', 'See you at the corner at seven?', 'primary'),
          ('Reminder', 'Water the plants', 'accent'), ('Payment received', 'Your invoice is paid', 'soft')]
_FOUND = [('Desk lamp, brass', 'Lighting, 4.8 stars'), ('Floor lamp with shade', 'Lighting, in stock'), ('Lamp shade, linen', 'Home, three colours')]
_ITEMS = [('Canvas tote', 1, 24.0), ('Ceramic mug', 2, 12.5), ('Notebook', 3, 4.0)]

# (name, width at 1080p, draw(ctx, x, y, w, k, t) -> anchors with 'box', states [(k, t)] checked, strip [(k, t)])
APP = [
    ('toggle', 120, lambda c, x, y, w, k, t: {'box': toggle(c, x, y, w / 1.8, k)},
     [(0, 0), (0.5, 0), (1, 0)], [(i / 6, 0) for i in range(7)]),
    ('button', 320, lambda c, x, y, w, k, t: {'box': button(c, x, y, w, w * 0.26, 'Continue', press=min(1, k * 2) if k < 0.5 else max(0, 2 - k * 2.6),
                                                             done=C.lin(k, 0.7, 1.0))},
     [(0, 0), (0.5, 0), (1, 0)], [(i / 6, 0) for i in range(7)]),
    ('field', 400, lambda c, x, y, w, k, t: {'box': field(c, x, y + w * 0.1, w, w * 0.16, 'Email', 'alex@example.com', typed=k, focus=1.0, t=t)},
     [(0, 0), (0.5, 0), (1, 0.4)], [(i / 6, i * 0.25) for i in range(7)]),
    ('form', 400, lambda c, x, y, w, k, t: form(c, x, y, w, 'Create account', ('Name', 'Email', 'Password'), ('Alex', 'alex@example.com', 'secret12'),
                                                filled=min(3.0, k * 4), press=math.sin(math.pi * C.lin(k, 0.75, 0.9)), done=C.lin(k, 0.88, 1.0), t=t, secret=(2,)),
     [(0, 0), (0.4, 0), (0.8, 0), (1, 0)], [(i / 6, i * 0.3) for i in range(7)]),
    ('settings', 400, lambda c, x, y, w, k, t: settings(c, x, y, w, _SETTINGS, (1, 0, 1, 1, 0), flip=1, flip_k=k, title='Settings'),
     [(0, 0), (0.5, 0), (1, 0)], [(i / 6, 0) for i in range(7)]),
    ('stepper', 520, lambda c, x, y, w, k, t: stepper(c, x, y, w, ('Cart', 'Address', 'Payment', 'Done'), at=k * 3),
     [(0, 0), (0.5, 0), (1, 0)], [(i / 6, 0) for i in range(7)]),
    ('calendar', 400, lambda c, x, y, w, k, t: calendar(c, x, y, w, 'June', first=2, days=30, today=12,
                                                        marks={4: 'secondary', 18: 'accent', 23: 'primary'}, pick=21, pick_k=k),
     [(0, 0), (0.5, 0), (1, 0)], [(i / 6, 0) for i in range(7)]),
    ('map card', 400, lambda c, x, y, w, k, t: map_card(c, x, y, w, 'Corner Bakery', 'Open until six, 400 m away', drop=k, t=t),
     [(0, 0), (0.4, 0), (0.8, 0), (1, 0.5)], [(i / 6, max(0, i - 5) * 0.4) for i in range(7)]),
    ('player', 520, lambda c, x, y, w, k, t: player(c, x, y, w, 'Slow Tide', 'Juniper Row', pos=0.2 + 0.6 * k, playing=C.lin(k, 0.0, 0.2), t=t),
     [(0, 0), (1, 1.0)], [(i / 6, i * 0.2) for i in range(7)]),
    ('call tile', 320, lambda c, x, y, w, k, t: call_tile(c, x, y, w, w * 0.72, 'Ana', speaking=k, t=t),
     [(0, 0), (1, 0.3)], [(min(1, i / 3), i * 0.12) for i in range(7)]),
    ('notifications', 400, lambda c, x, y, w, k, t: notifications(c, x, y, w, _NOTES, k=k * 4),
     [(0, 0), (0.1, 0), (0.375, 0), (0.6, 0), (0.675, 0), (0.975, 0), (1, 0)], [(i / 6, 0) for i in range(7)]),
    ('search', 400, lambda c, x, y, w, k, t: search_results(c, x, y, w, 'lamp', _FOUND, typed=min(1, k * 2.5), shown=max(0, k * 5 - 1.6) if k > 0.32 else 0,
                                                             pick=1 if k > 0.95 else None, t=t),
     [(0, 0), (0.3, 0), (0.5, 0), (1, 0)], [(i / 6, i * 0.2) for i in range(7)]),
    ('checkout', 400, lambda c, x, y, w, k, t: checkout(c, x, y, w, 'Order summary', _ITEMS, (('Delivery', 4.99), ('Discount', -5.0)),
                                                        k=min(1, k * 1.3), press=math.sin(math.pi * C.lin(k, 0.78, 0.9)), done=C.lin(k, 0.9, 1.0)),
     [(0, 0), (0.4, 0), (0.85, 0), (1, 0)], [(i / 6, 0) for i in range(7)]),
    ('skeleton', 400, lambda c, x, y, w, k, t: {'box': skeleton(c, x, y, w, 3, t=t, loaded=C.lin(k, 0.6, 1.0), content=_feed)},
     [(0, 0), (0.8, 0.3), (1, 0)], [(i / 6, i * 0.2) for i in range(7)]),
]


def measure(fn):
    """draw fn(ctx) (1080p units) with the containment check on: (what fn returned, logged boxes, spills); a spill is
    a word that pokes out of its container, crowds its edge or overlaps another thing in it"""
    import cairo
    rs = cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None)
    ctx = cairo.Context(rs)
    old = C.RS, C.LOG, C.SPILL
    C.RS, C.LOG, C.SPILL = 1.0, [], []
    C._HOLD[:] = []
    C._ROOM.clear()
    try:
        got = fn(ctx)
        log, spill = C.LOG, C.SPILL
    finally:
        C.RS, C.LOG, C.SPILL = old
        C._HOLD[:] = []
        C._ROOM.clear()
    rs.finish()
    return got, log, spill


TOL = 2.0


def app_problems(name, w, draw, states, shrink=0.0):
    """what is wrong with one piece in these states: a spill (words out of their card, too near its edge, or over
    each other), something logged outside the box it returns, or a letter the font lacks. shrink: the self-test's
    fault (the returned box made that much smaller)."""
    bad = []
    C.MISSING.clear()
    for k, t in states:
        got, log, spill = measure(lambda c: draw(c, 100.0, 100.0, float(w), k, t))
        bx, by, bw, bh = got['box']
        bx, by, bw, bh = bx + bw * shrink / 2, by + bh * shrink / 2, bw * (1 - shrink), bh * (1 - shrink)
        for x0, y0, x1, y1, tag, why in spill:
            bad.append(f'{name} k={k:.2f}: {tag!r} {why}')
        for x0, y0, x1, y1, tag in log:
            if x0 < bx - TOL or y0 < by - TOL or x1 > bx + bw + TOL or y1 > by + bh + TOL:
                bad.append(f'{name} k={k:.2f}: {tag!r} is outside the box it returns')
                break
    for ch, f in sorted(C.MISSING):
        bad.append(f'{name}: the font {f} has no {ch!r}')
    C.MISSING.clear()
    return bad


def app_selftest():
    """the check catches what it is for: words pushed out of a card, two lines of words drawn over each other, and
    a box that does not hold the piece. Returns the faults it missed (empty: all caught)."""
    missed = []
    def out_of_card(c, x, y, w, k, t):
        with look.card(c, x, y, w, w * 0.3, 'paper', 20, 'card'):
            C.text(c, 'a line too long for its card', x + w * 0.5, y + w * 0.2, w * 0.08, S().ink, 'text', 'l')
        return {'box': (x, y, w, w * 0.3)}
    def on_top(c, x, y, w, k, t):
        with look.card(c, x, y, w, w * 0.5, 'paper', 20, 'card'):
            C.text_box(c, 'Title', x + 20, y + 30, w * 0.5, 60, 30, S().ink, 'text', align='l')
            C.text_box(c, 'Subtitle', x + 50, y + 44, w * 0.5, 60, 30, S().ink, 'text', align='l')     # half over the title
        return {'box': (x, y, w, w * 0.5)}
    if not app_problems('out of card', 400, out_of_card, [(0, 0)]):
        missed.append('words out of their card')
    if not app_problems('on top', 400, on_top, [(0, 0)]):
        missed.append('two lines over each other')
    nm, w, draw, states, _ = APP[4]
    if not app_problems(nm, w, draw, states[:1], shrink=0.2):
        missed.append('a box that does not hold the piece')
    if app_problems(nm, w, draw, states[:1]):
        missed.append('a false alarm on a good piece')
    return missed


def app_report(verbose=False):
    """run the check on every app-screen piece in its states and the self-test; print and return the problems"""
    bad = []
    n = 0
    for name, w, draw, states, strip in APP:
        st = list(states) + [p for p in strip if p not in states]      # its states and every frame of its strip
        n += len(st)
        b = app_problems(name, w, draw, st)
        if verbose:
            print(f'  {name:14s} {len(st):2d} state(s)  {"ok" if not b else str(len(b)) + " problem(s)"}')
        bad += b
    missed = app_selftest()
    for b in bad:
        print('  ' + b)
    print(f'app check: {len(APP)} pieces, {n} states, {len(bad)} problem(s); self-test '
          + ('catches all 3 faults and passes a good piece' if not missed else 'MISSED: ' + ', '.join(missed)))
    return bad + missed


def _load(brand):
    """load the brand for a sheet (default: examples/blank)"""
    import os
    from . import style
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    style.load(brand or os.path.join(root, 'examples', 'blank', 'brand.json'))


def app_sheet(path, brand=None, scale=0.75):
    """a contact sheet of the app-screen pieces at rest, in three columns, with four call tiles under them"""
    import os
    import cairo
    _load(brand)
    s = S()
    cols = [[('form', 0.82), ('stepper', 0.4), ('player', 0.0), ('skeleton', 0.0)],
            [('settings', 0.0), ('calendar', 1.0), ('search', 1.0)],
            [('checkout', 0.77), ('notifications', 0.75), ('map card', 1.0)]]
    cw, gap, lab = 560, 44, 34
    W_ = 3 * cw + 4 * gap
    by_name = {a[0]: a for a in APP}
    def height(nm, k):
        got, _, _ = measure(lambda c: by_name[nm][2](c, 0, 0, cw, k, 0.4))
        return got['box'][3]
    colh = [sum(height(nm, k) + lab + gap for nm, k in col) for col in cols]
    th = 250
    H_ = int(max(colh) + gap + lab + th + gap * 2)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(W_ * scale), int(H_ * scale))
    ctx = cairo.Context(surf)
    ctx.scale(scale, scale)
    old = C.RS
    C.RS = scale
    try:
        ctx.set_source_rgba(*_cn('bg', 'paper')); ctx.paint()
        for j, col in enumerate(cols):
            x = gap + j * (cw + gap)
            y = gap
            for nm, k in col:
                C.text(ctx, nm, x + 4, y + 20, 18, C.alpha(_on_col(_cn('bg', 'paper')), 0.6), 'mono', 'l')
                got = by_name[nm][2](ctx, x, y + lab, cw, k, 0.4)
                y += lab + got['box'][3] + gap
        y = max(colh) + gap
        tw = (W_ - gap * 5) / 4
        C.text(ctx, 'call tile', gap + 4, y + 20, 18, C.alpha(_on_col(_cn('bg', 'paper')), 0.6), 'mono', 'l')
        for i, (nm, sp, mu, cam, shirt) in enumerate((('Ana', 1.0, False, True, 'secondary'), ('Leo', 0.0, True, True, 'accent'),
                                                      ('Mia', 0.0, False, False, 'primary'), ('Rui', 0.0, False, True, 'soft'))):
            call_tile(ctx, gap + i * (tw + gap), y + lab, tw, th, nm, speaking=sp, muted=mu, t=0.3, cam=cam, shirt=shirt)
    finally:
        C.RS = old
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    surf.write_to_png(path)
    return path


def app_strips(path, brand=None, scale=0.5, names=None):
    """each app-screen piece's move as a row of seven frames (its strip), for review"""
    import os
    import cairo
    _load(brand)
    s = S()
    rows = [a for a in APP if names is None or a[0] in names]
    fw, gap, side = 300, 24, 190
    heights = []
    for name, w, draw, states, strip in rows:
        hh = 0
        for k, t in strip:
            got, _, _ = measure(lambda c: draw(c, 0, 0, fw if name != 'toggle' else fw * 0.5, k, t))
            b = got['box']
            hh = max(hh, b[1] + b[3])
        heights.append(hh)
    W_ = side + 7 * (fw + gap) + gap
    H_ = sum(h + gap * 2 for h in heights) + gap
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(W_ * scale), int(H_ * scale))
    ctx = cairo.Context(surf)
    ctx.scale(scale, scale)
    old = C.RS
    C.RS = scale
    try:
        ctx.set_source_rgba(*_cn('bg', 'paper')); ctx.paint()
        y = gap
        for (name, w, draw, states, strip), hh in zip(rows, heights):
            C.text(ctx, name, gap, y + 28, 22, C.alpha(_on_col(_cn('bg', 'paper')), 0.65), 'mono', 'l')
            for i, (k, t) in enumerate(strip):
                x = side + gap + i * (fw + gap)
                draw(ctx, x, y, fw if name != 'toggle' else fw * 0.5, k, t)
                C.text(ctx, f'k {k:.2f}', x, y + hh + 26, 16, C.alpha(_on_col(_cn('bg', 'paper')), 0.5), 'mono', 'l')
            y += hh + gap * 2
    finally:
        C.RS = old
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    surf.write_to_png(path)
    return path


if __name__ == '__main__':
    import argparse, sys
    ap = argparse.ArgumentParser(description='app-screen pieces in the film\'s look')
    ap.add_argument('--sheet', help='write a contact sheet of the app-screen pieces at rest')
    ap.add_argument('--strips', help='write each piece\'s move, seven frames a row')
    ap.add_argument('--check', action='store_true', help='every piece holds its words in its card, and stays in its box')
    ap.add_argument('--brand', help='brand.json to draw them in (default: examples/blank)')
    ap.add_argument('--scale', type=float, default=0.75)
    a = ap.parse_args()
    if a.sheet:
        print(app_sheet(a.sheet, a.brand, a.scale))
    if a.strips:
        print(app_strips(a.strips, a.brand, min(a.scale, 0.75)))
    if a.check:
        _load(a.brand)
        sys.exit(1 if app_report(verbose=True) else 0)
    if not (a.sheet or a.strips or a.check):
        ap.print_help()
