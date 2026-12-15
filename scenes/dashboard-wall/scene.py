"""Dashboard wall: a control room at night. A wall of screens with live charts, a console with an operator's chair,
room on the floor for people watching, and light that takes the colour of the news.

dial 0: every number is good; the big line climbs in the ok tone and the room is lit by it. Going up the wall turns
screen by screen: the big line bends over and falls, the bars drop, the gauge swings into its last zone, the shares
go bad, the status screen takes the alarm tone and a warning sign grows on it, and the room's light follows (the
floor, the downlights, a beacon turning under the ceiling). `trouble(dial)` is how far the wall has turned.
The film writes its own numbers into the boxes: `headline` and `delta` on the big screen, `value_1` .. `value_4` on
the small ones (stand-in bars sit there until it does: pass blank=True, or a tuple of those names). A whole screen can
be the film's: blank=('big',) or ('screen_2',) leaves its face lit and empty (`big`, `screen_1` .. `screen_4`, `chart`).
People: `watcher_1`, `watcher_2` (feet, on the floor, person_h tall, backs to the camera) and `operator` (chest
bottom, in the chair at the console; the chair's back is drawn over them in front()).
Anchors: big, chart, headline, delta, tip (the end of the big line at dial 0), screen_i, value_i, alarm (the status
screen), watcher_1, watcher_2, operator, person_h, floor (the line where the wall meets it), beacon.
16:9 puts the big screen between two columns; 9:16 puts it on top of a two-by-two block.
"""
import math
from motionkit import core as C, look, amb, data, widgets
from motionkit.scenes import tone, fit, landscape, glow

STANDINS = {'watcher_1': 'stand', 'watcher_2': 'stand', 'operator': ('bust', 0.8)}
_BARS = (3.0, 3.6, 4.4, 5.0, 6.1, 7.0, 8.2, 9.3)


def trouble(dial, a=0.12, b=0.9):
    """0..1: how far the news has turned at this dial (good until a, all bad by b)"""
    return C.smooth(C.lin(C.clamp(dial), a, b))


def _mood(e):
    """the colour of a number at this share of the trouble: the ok tone, the brand's accent on the way, the alarm tone"""
    s = look.S()
    return C.mixc(tone('ok'), s.accent, e * 2) if e < 0.5 else C.mixc(s.accent, tone('alarm'), e * 2 - 1)


def _geo():
    """the room's own geometry for this screen size: the screens' outer boxes, the floor line, the people, the console"""
    W, H = C.W, C.H
    if landscape():
        g = H * 0.016
        top, bot = H * 0.095, H * 0.6
        sw, sh = W * 0.235, (bot - top - g) / 2
        return {'big': (W * 0.31, top, W * 0.38, bot - top), 'bot': bot, 'floor': H * 0.69, 'ph': H * 0.37, 'ceil': H * 0.055,
                'small': [(W * 0.06, top, sw, sh), (W * 0.06, top + sh + g, sw, sh), (W * 0.705, top, sw, sh), (W * 0.705, top + sh + g, sw, sh)],
                'people': {'watcher_1': (W * 0.715, H * 0.955), 'watcher_2': (W * 0.82, H * 0.985), 'operator': (W * 0.2, H * 1.0)},
                'desk': (W * 0.03, H * 0.875, W * 0.38), 'lights': (0.14, 0.38, 0.62, 0.86)}
    g = W * 0.02
    top = H * 0.075
    bh = H * 0.28
    sw, sh = (W * 0.9 - g) / 2, H * 0.135
    y1 = top + bh + g
    return {'big': (W * 0.05, top, W * 0.9, bh), 'bot': y1 + 2 * sh + g, 'floor': H * 0.705, 'ph': H * 0.235, 'ceil': H * 0.045,
            'small': [(W * 0.05, y1, sw, sh), (W * 0.05, y1 + sh + g, sw, sh), (W * 0.05 + sw + g, y1, sw, sh), (W * 0.05 + sw + g, y1 + sh + g, sw, sh)],
            'people': {'watcher_1': (W * 0.64, H * 0.95), 'watcher_2': (W * 0.83, H * 0.975), 'operator': (W * 0.27, H * 1.0)},
            'desk': (W * 0.03, H * 0.9, W * 0.5), 'lights': (0.2, 0.5, 0.8)}


def _in(box):
    """a screen's face: its outer box less the bezel"""
    b = min(C.W, C.H) * 0.007
    return (box[0] + b, box[1] + b, box[2] - 2 * b, box[3] - 2 * b)


def layout():
    """anchors for this screen size"""
    G = _geo()
    U = min(C.W, C.H)
    bx, by, bw, bh = _in(G['big'])
    pad = U * 0.022
    A = {'person_h': G['ph'], 'floor': G['floor'], 'big': (bx, by, bw, bh),
         'headline': (bx + pad, by + pad, bw * 0.34, bh * 0.17), 'delta': (bx + pad + bw * 0.37, by + pad + bh * 0.06, bw * 0.17, bh * 0.1),
         'chart': (bx + pad * 1.4, by + bh * 0.3, bw - pad * 2.8, bh * 0.54), 'beacon': (C.W * 0.5, G['ceil'] + U * 0.014)}
    for i, box in enumerate(G['small']):
        x, y, w, h = _in(box)
        A[f'screen_{i + 1}'] = (x, y, w, h)
        A[f'value_{i + 1}'] = (x + pad * 0.8, y + pad * 0.8, w * 0.36, h * 0.2)
    A['alarm'] = A['screen_4']
    A.update(G['people'])
    cx, cy, cw, ch = A['chart']
    A['tip'] = (cx + cw, cy + ch * (1 - _series(0.0, 0.0)[-1]))
    A['_'] = G
    return A


def framings():
    """camera keys: wide (the room), medium (16:9 the wall; 9:16 the people under it), close (the big chart where it turns), insert (the status screen)"""
    W, H = C.W, C.H
    A = layout()
    cx, cy, cw, ch = A['chart']
    ax, ay, aw, ah = A['alarm']
    if landscape():
        return {'wide': (1.0, W / 2, H / 2), 'medium': fit(1.55, W * 0.5, H * 0.36), 'close': fit(W / (cw * 1.12), cx + cw / 2, cy + ch * 0.62),
                'insert': fit(W / (aw * 1.2), ax + aw / 2, ay + ah / 2)}
    return {'wide': (1.0, W / 2, H / 2), 'medium': fit(1.32, W * 0.58, H * 0.76), 'close': fit(3.3, cx + cw * 0.86, A['big'][1] + A['big'][3] * 0.5),
            'insert': fit(W / (aw * 1.14), ax + aw / 2, ay + ah / 2)}


def _is_blank(o, name):
    """did the film ask to leave this box or screen empty?"""
    b = o.get('blank', ())
    return b is True or (not isinstance(b, bool) and name in b)


def _series(d, t, n=26):
    """the big line's values (0..1) at this dial: climbing; then, from its middle on, turning over and falling"""
    e = trouble(d, 0.1, 0.72)
    p = n // 2
    peak = 0.16 + 0.66 * (p / (n - 1)) ** 1.2
    out = []
    for i in range(n):
        u = i / (n - 1)
        v = 0.16 + 0.66 * u ** 1.2 + 0.035 * math.sin(i * 1.9) + 0.02 * math.sin(i * 0.7 + 1.0)
        if i > p:
            q = (i - p) / (n - 1 - p)
            fall = peak + 0.05 * math.sin(q * math.pi) * (1 - q) - (peak - 0.07) * C.smooth(q) + 0.03 * math.sin(i * 1.9) * (1 - q)
            v = C.mix(v, fall, e)
        out.append(v + 0.012 * math.sin(i * 0.9 - t * 1.6))                # the feed is live: a ripple runs along it
    return out


def _number(ctx, box, col):
    """the stand-in for a number the film writes: one heavy bar and a short light one, like digits and their unit"""
    s = look.S()
    x, y, w, h = box
    C.rect(ctx, x, y + h * 0.18, w * 0.58, h * 0.64, col, h * 0.14)
    C.rect(ctx, x + w * 0.64, y + h * 0.5, w * 0.24, h * 0.32, C.alpha(s.muted, 0.7), h * 0.1)


def _screen(ctx, box, tint=None, k=0.0):
    """one screen: a dark bezel and its lit face (tinted toward `tint` by k); returns the face's box"""
    s = look.S()
    x, y, w, h = box
    b = min(C.W, C.H) * 0.007
    look.block(ctx, lambda: C.rrect(ctx, x, y, w, h, b * 1.1), C.mixc(s.ink, tone('metal'), 0.16), shadow=False)
    face = C.mixc(tone('screen'), s.ink, 0.35)
    if tint is not None:
        face = C.mixc(face, tint, k)
    f = _in(box)
    ctx.set_source(C.lgrad(0, f[1], 0, f[1] + f[3], [(0, C.mixc(face, s.paper, 0.07)), (1, face)]))
    ctx.rectangle(*f); ctx.fill()
    return f


def _grid(ctx, box, nx, ny):
    """faint rules behind a chart"""
    s = look.S()
    x, y, w, h = box
    for i in range(1, ny):
        C.rect(ctx, x, y + h * i / ny - 1, w, 2, C.alpha(s.paper, 0.07))
    for i in range(1, nx):
        C.rect(ctx, x + w * i / nx - 1, y, 2, h, C.alpha(s.paper, 0.045))


def _glass(ctx, f, t, i, led):
    """what makes it a screen: a slow scan band, a slant of glare, a status light on the bezel"""
    s = look.S()
    x, y, w, h = f
    yy = y + ((t * 0.1 + i * 0.37) % 1.4 - 0.2) * h
    with C.clip(ctx, lambda: ctx.rectangle(x, y, w, h)):
        ctx.set_source(C.lgrad(0, yy - h * 0.14, 0, yy + h * 0.14, [(0, C.alpha(s.paper, 0.0)), (0.5, C.alpha(s.paper, 0.055)), (1, C.alpha(s.paper, 0.0))]))
        ctx.rectangle(x, yy - h * 0.14, w, h * 0.28); ctx.fill()
        C.poly(ctx, [(x + w * 0.62, y), (x + w * 0.8, y), (x + w * 0.56, y + h), (x + w * 0.38, y + h)]); C.fill(ctx, C.alpha(s.paper, 0.022))
    b = min(C.W, C.H) * 0.007
    C.circle(ctx, x + w - b * 1.2, y + h + b * 0.5, b * 0.28, C.alpha(led, 0.55 + 0.45 * (math.sin(t * 2.3 + i * 1.7) > -0.3)))


def _head(ctx, f, name, col, o, U):
    """a small screen's top row: a dot of its mood, the box for the film's number, a short title bar"""
    s = look.S()
    x, y, w, h = f
    pad = U * 0.022
    vb = (x + pad * 0.8, y + pad * 0.8, w * 0.36, h * 0.2)
    if not _is_blank(o, name):
        _number(ctx, vb, col)
    C.rect(ctx, x + w - pad * 0.8 - w * 0.2, y + pad * 0.8 + h * 0.05, w * 0.2, h * 0.035, C.alpha(s.muted, 0.55), h * 0.017)
    C.rect(ctx, x + w - pad * 0.8 - w * 0.12, y + pad * 0.8 + h * 0.12, w * 0.12, h * 0.03, C.alpha(s.muted, 0.32), h * 0.015)
    return (x + pad, y + h * 0.36, w - pad * 2, h * 0.56)


def _big(ctx, A, t, d, o):
    """the big screen: the number, the line that climbs and then turns, its target, a ticker along the bottom"""
    s = look.S()
    U = min(C.W, C.H)
    G = A['_']
    e = trouble(d, 0.1, 0.72)
    col = _mood(e)
    f = _screen(ctx, G['big'])
    x, y, w, h = f
    if _is_blank(o, 'big'):
        _glass(ctx, f, t, 0, col)
        return
    with C.clip(ctx, lambda: ctx.rectangle(x, y, w, h)):
        if not _is_blank(o, 'headline'):
            _number(ctx, A['headline'], C.mixc(s.paper, col, 0.25))
        if not _is_blank(o, 'delta'):
            dx, dy, dw, dh = A['delta']
            C.rect(ctx, dx, dy, dw, dh, C.alpha(col, 0.22), dh * 0.3)
            with C.at(ctx, dx + dh * 0.62, dy + dh * 0.5, rot=math.pi * e):          # the arrow turns over with the news
                C.poly(ctx, [(0, -dh * 0.26), (dh * 0.26, dh * 0.2), (-dh * 0.26, dh * 0.2)]); C.fill(ctx, col)
            C.rect(ctx, dx + dh * 1.15, dy + dh * 0.32, dw - dh * 1.6, dh * 0.36, col, dh * 0.12)
        for j in range(3):                                                           # a legend: three quiet pills
            C.rect(ctx, x + w - U * 0.03 - w * 0.09 * (j + 1), y + U * 0.036, w * 0.07, h * 0.03, C.alpha(s.muted, 0.5 - 0.12 * j), h * 0.015)
        box = A['chart']
        cx, cy, cw, ch = box
        _grid(ctx, box, 6, 4)
        v0 = _series(0.0, 0.0)
        ctx.new_path(); ctx.move_to(cx, cy + ch * (1 - v0[0])); ctx.line_to(cx + cw, cy + ch * 0.1)   # where it was meant to go
        ctx.set_dash([U * 0.012, U * 0.012]); C.stroke(ctx, C.alpha(s.paper, 0.3), U * 0.003); ctx.set_dash([])
        tip = data.line_chart(ctx, box, _series(d, t), 1.0, col=col, lw=U * 0.0075, fill=0.3, lo=0.0, hi=1.0, axis='muted')
        if tip:
            u = (t * 0.8) % 1.0
            ctx.new_path(); ctx.arc(tip[0], tip[1], U * 0.012 * (1 + 2.2 * u), 0, C.TAU); C.stroke(ctx, C.alpha(col, 0.7 * (1 - u)), U * 0.003)
        ty, th = y + h * 0.905, h * 0.04                                              # the ticker: blocks sliding left
        r = C.rnd(77)
        xs, span = 0.0, w * 1.7
        while xs < span:
            wj = w * r.uniform(0.035, 0.1)
            x0 = x + (xs - t * w * 0.035) % span - w * 0.2
            hot = r.random() < 0.3
            C.rect(ctx, x0, ty, wj, th, C.alpha(col if hot else s.muted, 0.75 if hot else 0.4), th * 0.3)
            xs += wj + w * 0.022
    _glass(ctx, f, t, 0, col)


def _small(ctx, A, t, d, o):
    """the four small screens: bars that drop, shares that go bad, a gauge that swings over, a status board that takes the alarm tone"""
    s = look.S()
    U = min(C.W, C.H)
    G = A['_']
    ok, bad = tone('ok'), tone('alarm')
    # 1: bars, each one dropping a moment after the one before
    f = _screen(ctx, G['small'][0])
    if not _is_blank(o, 'screen_1'):
        e = trouble(d, 0.2, 0.78)
        area = _head(ctx, f, 'value_1', _mood(e), o, U)
        _grid(ctx, area, 1, 3)
        vals, cols = [], []
        for i, v in enumerate(_BARS):
            ei = trouble(d, 0.2 + 0.035 * (len(_BARS) - 1 - i), 0.5 + 0.035 * (len(_BARS) - 1 - i) + 0.03)
            vals.append(C.mix(v, 2.7 - 0.29 * i, ei) * (1 + 0.02 * math.sin(t * 1.7 + i * 2.1)))
            cols.append(_mood(ei))
        with C.bleed():
            widgets.bars(ctx, area[0], area[1], area[2], area[3], vals, 1.0, colors=tuple(cols), vmax=10.0, gap=0.42)
    _glass(ctx, f, t, 1, _mood(trouble(d, 0.2, 0.78)))
    # 2: shares of a whole, and a ranking that shrinks
    f = _screen(ctx, G['small'][1])
    if not _is_blank(o, 'screen_2'):
        e = trouble(d, 0.3, 0.86)
        area = _head(ctx, f, 'value_2', _mood(e), o, U)
        r = min(area[3] * 0.47, area[2] * 0.17)
        data.donut(ctx, area[0] + r * 1.05, area[1] + area[3] * 0.5, r, [C.mix(0.76, 0.16, e), C.mix(0.16, 0.2, e), C.mix(0.08, 0.64, e)], 1.0,
                   cols=(ok, s.accent, bad), lw=r * 0.4, start=-math.pi / 2 + 0.05 * math.sin(t * 0.6))
        hb = (area[0] + r * 2.6, area[1] + area[3] * 0.06, area[2] - r * 2.6, area[3] * 0.88)
        data.hbars(ctx, hb, [C.mix(v, v * w_, e) * (1 + 0.015 * math.sin(t * 1.3 + j)) for j, (v, w_) in enumerate(((0.92, 0.35), (0.74, 0.5), (0.6, 0.2), (0.42, 0.3)))],
                   1.0, cols=(_mood(e),), track='muted', gap=0.42, vmax=1.0)
    _glass(ctx, f, t, 2, _mood(trouble(d, 0.3, 0.86)))
    # 3: a gauge with three zones; the needle swings from the first into the last
    f = _screen(ctx, G['small'][2])
    if not _is_blank(o, 'screen_3'):
        e = trouble(d, 0.15, 0.8)
        area = _head(ctx, f, 'value_3', _mood(e), o, U)
        r = min(area[3] * 0.82, area[2] * 0.3)
        gx, gy = area[0] + area[2] * 0.6, area[1] + area[3] * 0.94
        data.gauge(ctx, gx, gy, r, C.mix(0.2, 0.93, e) + 0.012 * math.sin(t * 2.1) + 0.008 * math.sin(t * 5.3), needle='paper', lw=r * 0.2,
                   zones=[(0.5, ok), (0.76, s.accent), (1.0, bad)])
        data.sparkline(ctx, (area[0], area[1] + area[3] * 0.5, area[2] * 0.22, area[3] * 0.4),
                       [0.5 + 0.4 * C.noise1(t * 0.45 + j * 0.4, 5) + (j / 9.0) * (e - 0.5) for j in range(10)], 1.0, col=_mood(e), lw=U * 0.0035)
    _glass(ctx, f, t, 3, _mood(trouble(d, 0.15, 0.8)))
    # 4: the status board: its lamps go over one by one, its face takes the alarm tone, a warning sign grows on it
    ea = trouble(d, 0.5, 0.86)
    pulse = 0.5 + 0.5 * math.sin(t * 5.0)
    f = _screen(ctx, G['small'][3], bad, 0.5 * ea * (0.8 + 0.2 * pulse))
    if not _is_blank(o, 'screen_4'):
        area = _head(ctx, f, 'value_4', C.mixc(_mood(trouble(d, 0.3, 0.7)), s.paper, 0.6 * ea), o, U)
        gw = area[2] * 0.5
        order = (5, 0, 7, 2, 8, 3, 1, 6, 4)
        cell = min(gw / 3, area[3] / 3)
        for j in range(9):
            ej = trouble(d, 0.3 + 0.045 * order[j], 0.38 + 0.045 * order[j])
            cxx, cyy = area[0] + (j % 3) * cell, area[1] + (j // 3) * cell
            lamp = C.mixc(ok, bad, ej)
            blink = 1.0 if ej < 0.5 else 0.72 + 0.28 * (math.sin(t * 6.0 + j) > 0)
            C.rect(ctx, cxx, cyy, cell * 0.84, cell * 0.84, C.alpha(C.mixc(lamp, s.paper, 0.5 * ea), 0.3 + 0.6 * ej * blink), cell * 0.16)
            C.circle(ctx, cxx + cell * 0.42, cyy + cell * 0.42, cell * 0.16, C.mixc(lamp, s.paper, 0.6 * ea))
        zx, zy = area[0] + area[2] * 0.76, area[1] + area[3] * 0.46
        zr = min(area[3] * 0.5, area[2] * 0.22)
        data.ring(ctx, zx, zy, zr, C.mix(1.0, 0.12, trouble(d, 0.3, 0.7)), col=C.mixc(_mood(trouble(d, 0.3, 0.7)), s.paper, 0.7 * ea), lw=zr * 0.13)
        tick = 1 - trouble(d, 0.25, 0.5)                                          # all is well: a tick, until it is not
        if tick > 0.01:
            with C.at(ctx, zx, zy, scale=tick):
                C.line(ctx, [(-zr * 0.34, zr * 0.02), (-zr * 0.08, zr * 0.28), (zr * 0.36, -zr * 0.26)], ok, zr * 0.14)
        sign = C.out_back(C.lin(d, 0.6, 0.78), 2.0)
        if sign > 0.01:
            with C.at(ctx, zx, zy + zr * 0.04, scale=sign * (1 + 0.04 * pulse)):
                _warning(ctx, zr * 0.62)
    _glass(ctx, f, t, 4, C.mixc(ok, bad, ea))


def _warning(ctx, r):
    """a warning sign r high from its middle: a rounded triangle with a bar and a dot"""
    s = look.S()
    pts = [(0, -r), (r * 1.05, r * 0.78), (-r * 1.05, r * 0.78)]
    ctx.new_path()
    for i, p in enumerate(pts):
        (ctx.move_to if i == 0 else ctx.line_to)(*p)
    ctx.close_path()
    ctx.set_line_join(1)
    C.stroke(ctx, s.paper, r * 0.3); C.poly(ctx, pts); C.fill(ctx, s.paper)
    C.rect(ctx, -r * 0.09, -r * 0.42, r * 0.18, r * 0.62, tone('alarm'), r * 0.09)
    C.circle(ctx, 0, r * 0.5, r * 0.12, tone('alarm'))


def _console(ctx, A, t, d):
    """the operator's console on the floor: a desk seen from behind the chair, two monitors facing us, a mug"""
    s = look.S()
    W, H = C.W, C.H
    U = min(W, H)
    x0, top, w = A['_']['desk']
    e = trouble(d)
    col = _mood(e)
    body = C.mixc(tone('night'), s.ink, 0.45)
    lip = U * 0.03
    C.soft_shadow(ctx, x0 + w / 2, top + lip * 0.4, w * 0.62, U * 0.03, 0.4)
    with C.bleed():
        look.block(ctx, lambda: ctx.rectangle(x0 - w * 0.02, top + lip, w * 1.04, H - top + 80), body, shadow=False)
    look.block(ctx, lambda: C.poly(ctx, [(x0 + w * 0.02, top), (x0 + w * 0.98, top), (x0 + w * 1.02, top + lip), (x0 - w * 0.02, top + lip)]),
               C.mixc(C.mixc(body, tone('metal'), 0.3), col, 0.12), shadow=False)
    C.rect(ctx, x0 - w * 0.02, top + lip, w * 1.04, U * 0.004, C.alpha(col, 0.5))                   # the wall's light on its edge
    mw = w * 0.27
    mh = mw * 0.62
    for j, q in enumerate((0.2, 0.8)):
        mx, my = x0 + w * q - mw / 2, top - U * 0.02 - mh
        C.rect(ctx, mx + mw * 0.44, my + mh, mw * 0.12, U * 0.022, C.mixc(s.ink, tone('metal'), 0.25))
        ctx.new_path(); C.oval(ctx, mx + mw / 2, top + U * 0.004, mw * 0.24, U * 0.007); C.fill(ctx, C.mixc(s.ink, tone('metal'), 0.3))
        look.block(ctx, lambda mx=mx, my=my: C.rrect(ctx, mx, my, mw, mh, U * 0.006), C.mixc(s.ink, tone('metal'), 0.16), shadow=False)
        f = (mx + U * 0.005, my + U * 0.005, mw - U * 0.01, mh - U * 0.01)
        C.rect(ctx, f[0], f[1], f[2], f[3], C.mixc(C.mixc(tone('screen'), s.ink, 0.2), col, 0.1))
        glow(ctx, mx + mw / 2, my + mh / 2, mw * 0.9, col, 0.1)
        if j == 0:
            data.sparkline(ctx, (f[0] + f[2] * 0.08, f[1] + f[3] * 0.3, f[2] * 0.84, f[3] * 0.5),
                           [0.5 + 0.42 * C.noise1(t * 0.5 + i * 0.33, 11) - 0.3 * e * i / 13 for i in range(14)], 1.0, col=col, lw=max(2.0, U * 0.003))
            C.rect(ctx, f[0] + f[2] * 0.08, f[1] + f[3] * 0.1, f[2] * 0.3, f[3] * 0.1, C.alpha(s.muted, 0.6), f[3] * 0.05)
        else:
            for i in range(5):                                                      # a log: lines arriving, the newest one lit
                k = (t * 0.55 + i * 0.2) % 1.0
                C.rect(ctx, f[0] + f[2] * 0.08, f[1] + f[3] * (0.12 + 0.16 * i), f[2] * (0.3 + 0.5 * C.rnd(i + int(t * 0.55 + i * 0.2)).random()), f[3] * 0.07,
                       C.alpha(col if i == 4 else s.muted, 0.35 + 0.5 * (i == 4) * (0.5 + 0.5 * math.sin(k * C.TAU))), f[3] * 0.03)
            if math.sin(t * 5.5) > 0:
                C.rect(ctx, f[0] + f[2] * 0.08, f[1] + f[3] * 0.9, f[2] * 0.07, f[3] * 0.06, C.alpha(s.paper, 0.8))
    kx = x0 + w * 0.5                                                              # a mug by the right monitor
    mgx = x0 + w * 0.955
    C.soft_shadow(ctx, mgx, top + lip * 0.5, U * 0.02, U * 0.005, 0.3)
    look.block(ctx, lambda: C.rrect(ctx, mgx - U * 0.013, top + lip * 0.5 - U * 0.034, U * 0.026, U * 0.034, U * 0.005), C.mixc(s.paper, body, 0.45), shadow=False)
    ctx.new_path(); ctx.arc(mgx + U * 0.013, top + lip * 0.5 - U * 0.017, U * 0.009, -math.pi / 2, math.pi / 2); C.stroke(ctx, C.mixc(s.paper, body, 0.45), U * 0.004)
    for q in range(-3, 4):                                                          # keys catching the screens' light
        C.rect(ctx, kx - w * 0.13 + (q + 3) * w * 0.035, top + lip * 0.36, w * 0.028, lip * 0.2, C.alpha(col, 0.25 + 0.12 * ((q + int(t * 3)) % 4 == 0)), 2)


def back(ctx, t, dial=0.0, **o):
    """the room: wall and ceiling, the wall of screens with its charts, the ledge under it, the lit floor, the console"""
    W, H = C.W, C.H
    s = look.S()
    U = min(W, H)
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    R = trouble(d, 0.3, 0.95)                                        # the room's light follows the wall, a little late
    beat = 1 + 0.16 * R * math.sin(t * 3.2)
    room = C.mixc(C.mixc(tone('glow'), tone('ok'), 0.5), tone('alarm'), R)
    wall = C.mixc(C.mixc(tone('night'), s.ink, 0.3), room, 0.06)
    fl, bot = G['floor'], G['bot']
    bx, by, bw, bh = G['big']
    x0 = min(b[0] for b in G['small'] + [G['big']])
    x1 = max(b[0] + b[2] for b in G['small'] + [G['big']])
    with C.bleed():
        ctx.set_source(C.lgrad(0, 0, 0, fl, [(0, C.mixc(wall, s.ink, 0.35)), (1, wall)]))
        ctx.rectangle(-400, -400, W + 800, fl + 400); ctx.fill()
        for i in range(1, 8):                                        # wall panels
            C.rect(ctx, W * i / 8 - 1.5, G['ceil'], 3, fl - G['ceil'], C.alpha(s.ink, 0.22))
        # the screens light the wall around them
        for i, b in enumerate([G['big']] + G['small']):
            e = (trouble(d, 0.1, 0.72), trouble(d, 0.2, 0.78), trouble(d, 0.3, 0.86), trouble(d, 0.15, 0.8), trouble(d, 0.4, 0.86))[i]
            glow(ctx, b[0] + b[2] / 2, b[1] + b[3] / 2, max(b[2], b[3]) * (0.86 if i else 0.8), _mood(e), (0.2 if i else 0.26) * (beat if i == 4 else 1))
        # the ceiling: a soffit with downlights
        ctx.set_source(C.lgrad(0, 0, 0, G['ceil'], [(0, C.mixc(wall, s.ink, 0.75)), (1, C.mixc(wall, s.ink, 0.5))]))
        ctx.rectangle(-400, -400, W + 800, G['ceil'] + 400); ctx.fill()
        C.rect(ctx, -400, G['ceil'] - U * 0.004, W + 800, U * 0.004, C.alpha(room, 0.3))
        for q in G['lights']:
            ctx.new_path(); C.oval(ctx, W * q, G['ceil'] - U * 0.012, U * 0.03, U * 0.007); C.fill(ctx, C.mixc(C.mixc(room, s.paper, 0.5), s.ink, 0.15))
            glow(ctx, W * q, G['ceil'], U * 0.14, room, 0.2 * beat)
    with C.bleed():
        _big(ctx, A, t, d, o)
        _small(ctx, A, t, d, o)
    # the beacon under the ceiling: dark until the wall has turned, then lit and turning
    kx, ky = A['beacon']
    Bk = trouble(d, 0.6, 0.85)
    C.rect(ctx, kx - U * 0.02, G['ceil'], U * 0.04, U * 0.006, C.mixc(s.ink, tone('metal'), 0.3))
    look.block(ctx, lambda: (ctx.arc(kx, G['ceil'] + U * 0.006, U * 0.014, 0, math.pi), ctx.close_path()),
               C.mixc(C.mixc(tone('alarm'), s.ink, 0.6), tone('alarm'), Bk * (0.75 + 0.25 * math.sin(t * 8.0))), shadow=False)
    # the ledge under the wall, with a strip of light and a spark running along it
    ledge = C.mixc(wall, s.ink, 0.42)
    with C.bleed():
        C.rect(ctx, -400, bot + (fl - bot) * 0.45, W + 800, (fl - bot) * 0.55 + 2, ledge)
    C.rect(ctx, x0, bot + (fl - bot) * 0.45, x1 - x0, U * 0.005, C.alpha(room, 0.85))
    run = (t * 0.09) % 1.0
    rx = x0 + (x1 - x0) * run
    seg = min((x1 - x0) * 0.06, x1 - rx)
    C.rect(ctx, rx, bot + (fl - bot) * 0.45, seg, U * 0.005, C.alpha(C.mixc(room, s.paper, 0.7), 0.95))
    for i in range(12):                                              # vents
        vx = x0 + (x1 - x0) * (0.04 + 0.92 * i / 11)
        for j in range(3):
            C.rect(ctx, vx - U * 0.012, bot + (fl - bot) * (0.62 + 0.1 * j), U * 0.024, U * 0.003, C.alpha(s.ink, 0.5))
    # the floor: dark and glossy; it carries each screen's light, the downlights' pools and lines that run to the wall
    floor = C.mixc(C.mixc(tone('night'), s.ink, 0.55), room, 0.05)
    with C.bleed():
        ctx.set_source(C.lgrad(0, fl, 0, H, [(0, C.mixc(floor, room, 0.16)), (0.5, floor), (1, C.mixc(floor, s.ink, 0.3))]))
        ctx.rectangle(-400, fl, W + 800, H - fl + 400); ctx.fill()
        with C.clip(ctx, lambda: ctx.rectangle(-400, fl, W + 800, H - fl + 400)):
            for i, b in enumerate([G['big']] + G['small']):
                e = (trouble(d, 0.1, 0.72), trouble(d, 0.2, 0.78), trouble(d, 0.3, 0.86), trouble(d, 0.15, 0.8), trouble(d, 0.4, 0.86))[i]
                sp = (b[1] + b[3] - by) / max(1.0, (bot - by))         # lower screens reflect nearer the wall
                ctx.save(); ctx.translate(b[0] + b[2] / 2, fl); ctx.scale(1.0, 0.42 if i else 0.6)
                glow(ctx, 0, 0, b[2] * 0.62, _mood(e), 0.34 * sp * (beat if i == 4 else 1))
                ctx.restore()
            for q in range(-7, 8):                                   # seams toward the wall
                C.line(ctx, [(W / 2 + q * W * 0.075, fl), (W / 2 + q * W * 0.26, H + 40)], C.alpha(s.paper, 0.05), max(1.5, U * 0.002))
            for j in range(1, 4):
                yy = fl + (H - fl) * (j / 4.0) ** 1.7
                C.rect(ctx, -400, yy, W + 800, max(1.5, U * 0.002), C.alpha(s.paper, 0.045))
            for q in G['lights']:
                ctx.save(); ctx.translate(W * q, fl + (H - fl) * 0.5); ctx.scale(1.0, 0.3)
                glow(ctx, 0, 0, U * 0.32, room, 0.17 * beat)
                ctx.restore()
        C.rect(ctx, -400, fl - 1, W + 800, max(2.0, U * 0.003), C.alpha(room, 0.35))
    _console(ctx, A, t, d)


def front(ctx, t, dial=0.0, **o):
    """the near layer: the back of the operator's chair, the beacon's sweep, the wall's light on the air, dust in it"""
    W, H = C.W, C.H
    s = look.S()
    U = min(W, H)
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    R = trouble(d, 0.3, 0.95)
    room = C.mixc(C.mixc(tone('glow'), tone('ok'), 0.5), tone('alarm'), R)
    ox, oy = A['operator']
    ph = A['person_h']
    cw = ph * 0.58
    top = oy - ph * 0.33
    chair = C.mixc(tone('night'), s.ink, 0.62)
    with C.bleed():
        look.block(ctx, lambda: C.rrect(ctx, ox - cw / 2, top, cw, H - top + 200, cw * 0.24), chair, shadow=False)
        C.rect(ctx, ox - cw * 0.3, top + cw * 0.2, cw * 0.6, H - top, C.alpha(s.ink, 0.18), cw * 0.12)        # its padded middle
        ctx.new_path(); ctx.arc(ox - cw / 2 + cw * 0.24, top + cw * 0.24, cw * 0.24, math.pi * 1.08, math.pi * 1.5)
        ctx.arc(ox + cw / 2 - cw * 0.24, top + cw * 0.24, cw * 0.24, math.pi * 1.5, math.pi * 1.92)
        C.stroke(ctx, C.alpha(room, 0.55), max(2.5, U * 0.004))                                             # the wall's light on its rim
    bx, by, bw, bh = G['big']
    glow(ctx, bx + bw / 2, by + bh * 0.6, max(W, H) * 0.62, room, 0.1 + 0.05 * R * (1 + math.sin(t * 3.2)) / 2)
    Bk = trouble(d, 0.6, 0.85)
    if Bk > 0.01:                                                    # the beacon turns: its light sweeps the room
        kx, ky = A['beacon']
        a = t * 2.4
        glow(ctx, kx, ky, U * 0.12, tone('alarm'), 0.55 * Bk)
        for sg in (1, -1):
            glow(ctx, kx + sg * math.cos(a) * W * 0.34, ky + U * 0.2 + abs(math.sin(a)) * U * 0.1, U * 0.55, tone('alarm'),
                 0.13 * Bk * (0.35 + 0.65 * abs(math.cos(a))))
    amb.specks(ctx, t, n=16, seed=8, col=C.mixc(room, s.paper, 0.5), box=(0, G['ceil'], W, G['floor'] - G['ceil']), size=(1.5, 3.5), speed=(4, 11), alpha=(0.12, 0.4))
