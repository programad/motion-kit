"""Browser with DevTools: a web page in a browser window, and the developer tools panel that slides in over its side.

The film writes its own words: the page in `page` (a landing page, a checkout), the address in `address`, code in the
rows of `code` (row_h tall each), a query in `search`. `devtools=k` (0..1) slides the panel in from the right (from the
bottom on a tall screen); `hl=row` lights one code row (`hl_k` 0..1 fades the light in); `code=False` leaves the rows empty for the film's own text.
dial 0: a calm page and grey code. dial 1: the console fills with red error badges and the page tab blinks.
Anchors: window, address, page, devtools, tabs_y, search, code, row_h, rows.
"""
import math
from motionkit import core as C, look
from motionkit.scenes import tone, fit, landscape

SHEET = {'close': {'devtools': 1.0, 'hl': 3}, 'insert': {'devtools': 1.0, 'hl': 3}}


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        win = (W * 0.04, H * 0.06, W * 0.92, H * 0.88)
    else:
        win = (W * 0.04, H * 0.05, W * 0.92, H * 0.9)
    x, y, w, h = win
    bar = min(W, H) * 0.075
    page = (x, y + bar * 2, w, h - bar * 2)
    px, py, pw, ph = page
    if landscape():
        dt = (px + pw * 0.5, py, pw * 0.5, ph)
    else:
        dt = (px, py + ph * 0.5, pw, ph * 0.5)
    dx, dy, dw, dh = dt
    tabs = dh * 0.08
    search = (dx + dw * 0.05, dy + tabs + dh * 0.03, dw * 0.9, dh * 0.08)
    code = (dx + dw * 0.1, dy + tabs + dh * 0.15, dw * 0.86, dh * 0.78)
    rows = 12
    return {'window': win, 'address': (x + w * 0.16, y + bar * 1.12, w * 0.6, bar * 0.76), 'page': page,
            'devtools': dt, 'tabs_y': dy + tabs / 2, 'search': search, 'code': code, 'row_h': code[3] / rows, 'rows': rows}


def framings():
    """camera keys: wide (the whole window), medium (the page), close (the panel), insert (the search and its rows)"""
    A = layout()
    px, py, pw, ph = A['page']
    dx, dy, dw, dh = A['devtools']
    sx, sy, sw, sh = A['search']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.25, px + pw * 0.38, py + ph * 0.45),
            'close': fit(min(C.W / dw, C.H / dh) * 0.92, dx + dw / 2, dy + dh / 2),
            'insert': fit(min(C.W / (sw * 1.1), C.H / (dh * 0.55)), sx + sw / 2, sy + dh * 0.25)}


def _slide(k):
    return C.inout(C.clamp(k))


def back(ctx, t, dial=0.0, devtools=0.0, hl=None, code=True, hl_k=1.0, **o):
    """the desk-coloured wall, the browser window, its page (left for the film) and the sliding DevTools panel"""
    A = layout()
    W, H = C.W, C.H
    s = look.S()
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, tone('wall'))
        r = C.rnd(4)
        for i in range(14):                                          # soft shapes drifting on the wall
            bx = (r.uniform(-200, W + 200) + t * r.uniform(-45, 45)) % (W + 400) - 200
            by = r.uniform(-100, H + 100) + 20 * C.wob(t, r.uniform(0.05, 0.15), i)
            C.circle(ctx, bx, by, r.uniform(40, 140), C.alpha(s.paper, 0.3))
    x, y, w, h = A['window']
    bar = A['address'][3] / 0.76
    look.block(ctx, lambda: C.rrect(ctx, x, y, w, h, s.radius), 'paper')
    with C.clip(ctx, lambda: C.rrect(ctx, x, y, w, h, s.radius)):
        C.rect(ctx, x, y, w, bar * 2, C.mixc(s.paper, s.muted, 0.25))
        for i, c in enumerate(('primary', 'accent', 'ok')):                   # the three window lights
            look.block(ctx, lambda i=i: ctx.arc(x + bar * (0.55 + i * 0.5), y + bar * 0.5, bar * 0.16, 0, C.TAU), tone(c) if c == 'ok' else c,
                       shadow=False, lw=3)
        blink = C.smooth(dial) * (0.5 + 0.5 * math.sin(t * 6))
        look.block(ctx, lambda: C.rrect(ctx, x + bar * 2.2, y + bar * 0.18, w * 0.22, bar * 0.82, bar * 0.2),
                   C.mixc(s.paper, tone('alarm'), 0.35 * blink), shadow=False, lw=3)        # the page's tab
        C.rect(ctx, x, y + bar - 2, w, 4, s.ink)
        ax, ay, aw, ah = A['address']
        look.block(ctx, lambda: C.rrect(ctx, ax, ay, aw, ah, ah / 2), 'paper', shadow=False, lw=3)
        C.rect(ctx, x, y + bar * 2 - 2, w, 4, s.ink)
        lp = (t * 0.35) % 1.0                                           # the page keeps loading: a bar runs under the address
        C.rect(ctx, x + w * C.inout(lp) * 0.8, y + bar * 2 - 8, w * 0.2 * math.sin(math.pi * lp), 6, s.col('secondary'))
        sp = t * 4                                                      # the tab's spinner
        ctx.new_path(); ctx.arc(x + bar * 2.5, y + bar * 0.6, bar * 0.16, sp, sp + 4.2)
        C.stroke(ctx, s.ink, 4)
        n = int(round(C.smooth(dial) * 9))                              # red warning badges on the toolbar
        for i in range(n):
            C.circle(ctx, x + w - bar * (0.6 + i * 0.42), y + bar * 1.5, bar * 0.17, tone('alarm'))
        C.rect(ctx, x, y + bar * 2, w, bar * 0.18, C.alpha(tone('alarm'), 0.85 * C.smooth(dial)))
    look.ink(ctx, lambda: C.rrect(ctx, x, y, w, h, s.radius))
    k = _slide(devtools)
    if k <= 0.001:
        return
    dx, dy, dw, dh = A['devtools']
    ox, oy = (dw * (1 - k), 0) if landscape() else (0, dh * (1 - k))
    px, py, pw, ph = A['page']
    with C.clip(ctx, lambda: C.rrect(ctx, px, py, pw, ph, s.radius * 0.5)):
        with C.at(ctx, ox, oy):
            panel = C.mixc(tone('screen'), s.ink, 0.35)
            C.soft_shadow(ctx, dx, dy + dh / 2, 30, dh * 0.5, 0.3)
            C.rect(ctx, dx, dy, dw + 40, dh + 40, panel)
            C.rect(ctx, dx, dy, 5, dh, s.ink) if landscape() else C.rect(ctx, dx, dy, dw, 5, s.ink)
            tb = A['tabs_y'] - dy
            C.rect(ctx, dx, dy, dw, tb * 2, C.mixc(panel, s.paper, 0.08))
            for i in range(5):                                              # tab pills (no words: the film labels them)
                look.block(ctx, lambda i=i: C.rrect(ctx, dx + dw * (0.03 + i * 0.16), dy + tb * 0.45, dw * 0.13, tb * 1.1, tb * 0.3),
                           C.mixc(panel, s.paper, 0.22 if i == 1 else 0.1), shadow=False, lw=0)
            errs = int(round(C.smooth(dial) * 6))
            for i in range(errs):                                           # red error badges pile up with the dial
                ex = dx + dw * (0.93 - i * 0.045)
                C.circle(ctx, ex, dy + tb, tb * 0.42, tone('alarm'))
            sx, sy, sw, sh = A['search']
            look.block(ctx, lambda: C.rrect(ctx, sx, sy, sw, sh, sh * 0.25), C.mixc(panel, s.paper, 0.12), shadow=False, lw=2)
            cx, cy, cw, chh = A['code']
            rh = A['row_h']
            for i in range(A['rows']):
                ry = cy + i * rh
                if hl is not None and i == hl and hl_k > 0:
                    glow = 0.65 + 0.35 * math.sin(t * 5)
                    C.rect(ctx, dx + 4, ry, dw - 4, rh, C.alpha(s.accent, (0.35 + 0.25 * glow) * hl_k))
                C.rect(ctx, dx + dw * 0.03, ry + rh * 0.35, dw * 0.04, rh * 0.3, C.alpha(s.paper, 0.25))   # the line number
                if code:
                    rr = C.rnd(100 + i)
                    ind = rr.choice((0, 1, 1, 2))
                    xx = cx + ind * cw * 0.05
                    for j in range(rr.randint(2, 4)):
                        ln = cw * rr.uniform(0.08, 0.22)
                        if xx + ln > cx + cw:
                            break
                        col = (s.accent, s.soft, tone('sky'), s.paper)[(i + j) % 4]
                        C.rect(ctx, xx, ry + rh * 0.3, ln, rh * 0.4, C.alpha(col, 0.75), rh * 0.12)
                        xx += ln + cw * 0.025
            caret = 0.5 + 0.5 * math.cos(t * 7)                             # a cursor blinking in the search
            C.rect(ctx, sx + sw * 0.04, sy + sh * 0.2, 3, sh * 0.6, C.alpha(s.paper, caret))


def front(ctx, t, dial=0.0, **o):
    """nothing stands in front of the window"""
    return None
