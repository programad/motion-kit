"""The drawing manner: flat fills by default; a light outline, or the sticker style's bold outline and hard
offset shadow, when the brand asks for them (outline, bold_outline, shadow in brand.json).

Films draw with these calls and never with bare cairo fills, so the whole look lives in this file plus brand.json.
To get another manner (no outline and soft shadows, gradients, a wobbly hand-drawn line...), rewrite `block`, `title`
and `backdrop`; every card, prop and character changes with them.
"""
import math
import cairo
from . import core as C
from . import style


def S():
    """the current brand"""
    return style.CURRENT


_PLAIN = 0


def _manner(part):
    """the brand's own way to draw `part` ('block', 'title', 'backdrop', 'ink'), or None for the kit's default"""
    name = getattr(S(), 'manner', None)
    if not name or _PLAIN:
        return None
    from . import manners
    return manners.MANNERS.get(name, {}).get(part)


def plain(fn, *a, **kw):
    """call a look function the default way from inside a manner (a manner that only adds to the kit's drawing)"""
    global _PLAIN
    _PLAIN += 1
    try:
        return fn(*a, **kw)
    finally:
        _PLAIN -= 1


def _k(ctx):
    """how much the current transform enlarges things, apart from the render scale"""
    m = ctx.get_matrix()
    return max(1e-4, math.sqrt(abs(m.xx * m.yy - m.xy * m.yx))) / C.RS


def line_w(ctx, lw=None):
    """outline width in the current units. It grows with a thing's size, but slower, so small things keep a visible line."""
    k = _k(ctx)
    return (S().outline if lw is None else lw) * k ** -0.5


def block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """THE primitive of the look: a shape with its hard shadow, its fill and its outline.
    path_fn() adds the shape to the current path (use the *_path functions of core, or ctx calls).
    With a hand-drawn brand ("hand" in brand.json) the line wobbles and boils, and the fill slips off its outline.
    A brand with a "manner" (motionkit/manners.py: marker, hud, terminal, cutout, wash...) draws it its own way."""
    m = _manner('block')
    if m:
        return m(ctx, path_fn, fill, shadow=shadow, outline=outline, lw=lw, shadow_k=shadow_k)
    s = S()
    fill = s.col(fill)
    hand = C.hand_on()
    if hand:
        raw = path_fn
        def path_fn():
            raw(); C.wobble_path(ctx)
    if shadow and (s.shadow[0] or s.shadow[1]):
        k = _k(ctx)
        f = C.RS * k ** 0.5 * shadow_k          # the shadow always falls the same way on the screen
        dx, dy = ctx.device_to_user_distance(s.shadow[0] * f, s.shadow[1] * f)
        ctx.save(); ctx.translate(dx, dy); ctx.new_path(); path_fn()
        C.src(ctx, s.shadow_color)
        if outline and s.outline:
            ctx.set_line_width(2 * line_w(ctx, lw)); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
        ctx.fill(); ctx.restore()
    if hand and (C.HAND['misreg'][0] or C.HAND['misreg'][1]):
        # printed out of register: the colour is laid down a little off, then the line is drawn where it belongs
        mx, my = ctx.device_to_user_distance(C.HAND['misreg'][0] * C.RS, C.HAND['misreg'][1] * C.RS)
        ctx.save(); ctx.translate(mx, my); ctx.new_path(); path_fn(); C.fill(ctx, fill); ctx.restore()
        if outline and s.outline:
            ctx.new_path(); path_fn(); C.stroke(ctx, s.ink, line_w(ctx, lw))
        return
    if outline and s.outline and fill[3] >= 0.999:
        # the outline goes on first, twice as wide, and the fill covers its inner half: a shape made of several
        # overlapping parts (a bubble and its tail) then gets ONE outline around the whole of it
        ctx.new_path(); path_fn()
        C.stroke(ctx, s.ink, 2 * line_w(ctx, lw))
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
    else:
        ctx.new_path(); path_fn(); C.src(ctx, fill)
        if outline and s.outline:
            ctx.fill_preserve(); C.stroke(ctx, s.ink, line_w(ctx, lw))
        else:
            ctx.fill()


def ink(ctx, path_fn, lw=None, col=None):
    """a detail line in the outline colour (a mouth, a crease, a tail); it wobbles too in a hand-drawn brand"""
    m = _manner('ink')
    if m:
        return m(ctx, path_fn, lw=lw, col=col)
    ctx.new_path(); path_fn()
    if C.hand_on():
        C.wobble_path(ctx)
    C.stroke(ctx, S().col(col) if col is not None else S().ink, line_w(ctx, lw))


def card(ctx, x, y, w, h, fill='paper', r=None, tag='card', shadow=True):
    """a rounded panel; it logs itself for the safe check. Draw what goes on it under `with look.card(...):` and the
    check holds it to the card: inside, padded from the edges, nothing overlapping (core.inside)"""
    r = S().radius if r is None else r
    block(ctx, lambda: C.rrect(ctx, x, y, w, h, r), fill, shadow=shadow)
    C.log_box(ctx, x, y, w, h, tag)
    return C.inside(ctx, x, y, w, h, tag)


def title(ctx, s, x, y, size, fill='paper', fname='display', align='c', shadow=True, per_char=None, lw=None, track=0.0):
    """display type in the look: outlined, with the hard shadow. size = cap height, y = baseline."""
    m = _manner('title')
    if m:
        return m(ctx, s, x, y, size, fill=fill, fname=fname, align=align, shadow=shadow, per_char=per_char, lw=lw, track=track)
    st = S()
    k = _k(ctx)
    o = (st.outline if lw is None else lw) * 1.2 * k ** -0.5
    sh = None
    if st.col(fill) == st.ink:              # type in the outline colour is plain: an outline would clog it
        return C.text(ctx, s, x, y, size, st.ink, fname, align, track, per_char)
    if shadow and (st.shadow[0] or st.shadow[1]):
        f = C.RS * k ** 0.5 * max(0.6, min(1.4, size / 90))
        dx, dy = ctx.device_to_user_distance(st.shadow[0] * f, st.shadow[1] * f)
        sh = (dx, dy, st.shadow_color)
    return C.text(ctx, s, x, y, size, st.col(fill), fname, align, track, per_char, shadow=sh,
                  outline=(o, st.ink) if st.outline else None)


def label(ctx, s, x, y, size, col='ink', fname='text', align='c', track=0.0):
    """plain text, no outline"""
    return C.text(ctx, s, x, y, size, S().col(col), fname, align, track)


def pill(ctx, s, cx, cy, size, fill='accent', col='ink', fname='text', shadow=True, tag=None):
    """a label in a capsule, sized to its text. Returns (w, h)."""
    w, h = C.pill_size(s, size, fname)
    block(ctx, lambda: C.rrect(ctx, cx - w / 2, cy - h / 2, w, h, h / 2), fill, shadow=shadow)
    C.log_box(ctx, cx - w / 2, cy - h / 2, w, h, tag or s)
    C.text_box(ctx, s, cx - w / 2, cy - h / 2, w, h, size, S().col(col), fname)
    return w, h


def bubble(ctx, x, y, w, h, fill='paper', tail='bl', r=None, tag='bubble'):
    """a speech bubble. tail: 'bl', 'br', 'tl', 'tr' (which corner the tail leaves from) or None."""
    r = min(S().radius if r is None else r, h / 2, w / 2)
    rt = max(0.0, min(r, w / 2 - 14))              # the tail needs a straight edge to stand on, also on a small round bubble
    def path():
        # one outline, tail included: laid over the box as a second shape, the tail would show as a seam in a see-through
        # fill and in a sketched line, and an upper tail (drawn the other way round) would cut a sliver out of the box
        if not tail:
            C.rrect(ctx, x, y, w, h, r)
            return
        a, b, tip = x + rt, min(x + rt + 40, x + w - rt), x + rt - 8        # its foot on the straight edge, and its point
        if tail[1] == 'r':
            a, b, tip = 2 * x + w - b, 2 * x + w - a, 2 * x + w - tip
        ctx.new_sub_path()
        ctx.arc(x + rt, y + rt, rt, math.pi, 1.5 * math.pi)
        if tail[0] == 't':
            ctx.line_to(a, y); ctx.line_to(tip, y - 38); ctx.line_to(b, y)
        ctx.arc(x + w - rt, y + rt, rt, -math.pi / 2, 0)
        ctx.arc(x + w - rt, y + h - rt, rt, 0, math.pi / 2)
        if tail[0] == 'b':
            ctx.line_to(b, y + h); ctx.line_to(tip, y + h + 38); ctx.line_to(a, y + h)
        ctx.arc(x + rt, y + h - rt, rt, math.pi / 2, math.pi)
        ctx.close_path()
    block(ctx, path, fill)
    C.log_box(ctx, x, y, w, h, tag)
    return C.inside(ctx, x, y, w, h, tag)      # `with look.bubble(...):` holds its words to it (see card)


def burst(ctx, x, y, r0, r1, n, col, rot=0.0, width=0.5):
    """sunburst rays (draw it under `with core.bleed():` when it is a backdrop)"""
    ctx.new_path()
    for i in range(n):
        a = rot + i * C.TAU / n
        da = width * math.pi / n
        C.poly(ctx, [(x + r0 * math.cos(a - da), y + r0 * math.sin(a - da)), (x + r1 * math.cos(a - da), y + r1 * math.sin(a - da)),
                     (x + r1 * math.cos(a + da), y + r1 * math.sin(a + da)), (x + r0 * math.cos(a + da), y + r0 * math.sin(a + da))])
    C.fill(ctx, S().col(col))


def backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """the whole screen: a flat colour with the brand's slow-drifting texture. Always the first call of a shot."""
    m = _manner('backdrop')
    if m:
        return m(ctx, t, col=col, pattern=pattern, tint=tint, drift=drift)
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()   # ignores the camera: no bare edge
        pattern = s.pattern if pattern is None else pattern
        mark = s.col(tint) if tint is not None else C.mixc(base, s.ink, 0.085)
        if pattern == 'dots':
            step = 54
            ox, oy = (t * drift[0]) % step, (t * drift[1]) % step
            ctx.new_path()
            for j in range(-4, C.H // step + 5):
                for i in range(-4, C.W // step + 5):
                    px, py = i * step + ox + (step / 2 if j % 2 else 0), j * step + oy
                    ctx.new_sub_path(); ctx.arc(px, py, 5, 0, C.TAU)
            C.fill(ctx, mark)
        elif pattern == 'grid':
            step = 72
            ox, oy = (t * drift[0]) % step, (t * drift[1]) % step
            ctx.new_path()
            for i in range(-4, C.W // step + 5):
                ctx.rectangle(i * step + ox, -300, 3, C.H + 600)
            for j in range(-4, C.H // step + 5):
                ctx.rectangle(-300, j * step + oy, C.W + 600, 3)
            C.fill(ctx, mark)


def character(ctx, draw, at=None, **kw):
    """a person, an animal, a mascot, a robot or a prop, drawn by draw(ctx), in the brand's manner: traced into its
    colours and redrawn with block() (motionkit/styled.py). at=(x, y): the point it stands on, so its hatching rides
    along when it moves. Returns what draw returned (a figure's rig)."""
    from . import styled
    return styled.character(ctx, draw, at=at, **kw)


def confetti(ctx, t, t0, n=60, seed=1, colors=('primary', 'secondary', 'accent', 'soft'), dur=2.6):
    """paper bits thrown up from below at t0; they fall out of the picture (edge-crossing on purpose)"""
    if t < t0 or t > t0 + dur:
        return
    r = C.rnd(seed)
    d = t - t0
    with C.bleed():
        for i in range(n):
            x0 = r.uniform(0.05, 0.95) * C.W
            vx, vy = r.uniform(-260, 260), r.uniform(-1500, -800)
            w, h, spin, ph = r.uniform(14, 30), r.uniform(8, 16), r.uniform(-9, 9), r.uniform(0, 6)
            col = S().col(colors[i % len(colors)])
            x = x0 + vx * d
            y = C.H + 40 + vy * d + 1100 * d * d
            with C.at(ctx, x, y, rot=ph + spin * d, sx=1.0, sy=abs(math.cos(ph + d * 5)) * 0.8 + 0.2):
                block(ctx, lambda: C.rrect(ctx, -w / 2, -h / 2, w, h, 3), col, shadow=False, lw=3)
