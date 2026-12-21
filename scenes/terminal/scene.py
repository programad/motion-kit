"""Terminal and IDE: a full-screen code window with a file tree, an editor and a terminal pane underneath.

The code is abstract bars that scroll and type themselves; the film writes its own words into `editor` and
`terminal` (the error that is the punchline, a deploy log). dial 0: clean code, a quiet terminal. dial 1: red
squiggles in the editor and a red stack trace filling the terminal. Anchors: window, editor, terminal, cursor, tree.
"""
import math
from motionkit import core as C, look
from motionkit.scenes import tone, fit, landscape


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    m = min(W, H) * 0.05
    x, y, w, h = m, m, W - 2 * m, H - 2 * m
    bar = h * 0.06 if landscape() else h * 0.035
    tree_w = w * 0.2 if landscape() else 0
    term_h = h * 0.32 if landscape() else h * 0.36
    body_y = y + bar
    ed = (x + tree_w, body_y, w - tree_w, h - bar - term_h)
    term = (x + tree_w, body_y + ed[3], w - tree_w, term_h)
    return {'window': (x, y, w, h), 'bar': bar, 'tree': (x, body_y, tree_w, h - bar), 'editor': ed, 'terminal': term,
            'line_h': ed[3] / 16, 'cursor': (ed[0] + ed[2] * 0.42, ed[1] + ed[3] * 0.55)}


def framings():
    """camera keys: wide (the window), close (the editor), insert (the terminal)"""
    A = layout()
    ex, ey, ew, eh = A['editor']
    tx, ty, tw, th = A['terminal']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'close': fit(1.35, ex + ew * 0.45, ey + eh * 0.5),
            'insert': fit(max(1.25, min(C.W / tw, C.H / th) * 0.92), tx + tw / 2, ty + th / 2)}


def _bars(ctx, x, y, w, lh, n, t, seed, dial, red_rows=(), typed=1.0, scroll=0.0, cols=None):
    """rows of code as coloured bars: indents, tokens of different lengths; red_rows get a squiggle under them"""
    s = look.S()
    r = C.rnd(seed)
    cols = cols or (s.primary, s.secondary, s.accent, s.soft, s.paper)
    for i in range(n + 2):
        row = i + int(scroll)
        rr = C.rnd(seed * 1000 + row)
        yy = y + (i - (scroll % 1)) * lh
        ind = rr.choice((0, 0, 1, 1, 2, 3))
        xx = x + 60 + ind * lh * 0.9
        C.rect(ctx, x + 10, yy + lh * 0.3, 28, lh * 0.4, C.alpha(s.muted, 0.5), 3)        # line number
        toks = rr.randint(1, 4)
        for k in range(toks):
            tw = rr.uniform(0.05, 0.22) * w
            if xx + tw > x + w - 20:
                break
            C.rect(ctx, xx, yy + lh * 0.25, tw, lh * 0.5, C.alpha(cols[rr.randrange(len(cols))], 0.9), lh * 0.2)
            xx += tw + lh * 0.4
        if row in red_rows and dial > 0.05:
            a = C.clamp((dial - 0.05) * 2.5)
            ctx.new_path()
            x0 = x + 60 + ind * lh * 0.9
            for j in range(int((xx - x0) / 10) + 1):
                ctx.line_to(x0 + j * 10, yy + lh * 0.86 + (3 if j % 2 else -3))
            C.stroke(ctx, C.alpha(tone('alarm'), a), 3)


def back(ctx, t, dial=0.0, **o):
    """the desk colour around the window, the window, its file tree, the code and the terminal's lines"""
    A = layout()
    W, H = C.W, C.H
    s = look.S()
    look.backdrop(ctx, t, 'bg')
    x, y, w, h = A['window']
    bar = A['bar']
    look.block(ctx, lambda: C.rrect(ctx, x, y, w, h, s.radius), tone('screen'))           # framings may crop it
    with C.clip(ctx, lambda: C.rrect(ctx, x, y, w, h, s.radius)):
        C.rect(ctx, x, y, w, bar, C.mixc(tone('screen'), s.ink, 0.35))
        for i, c in enumerate(('primary', 'accent', 'secondary')):
            C.circle(ctx, x + bar * 0.6 + i * bar * 0.5, y + bar / 2, bar * 0.16, s.col(c))
        # tabs
        for i in range(3):
            tx = x + w * (0.22 if landscape() else 0.3) + i * w * 0.16
            C.rect(ctx, tx, y + bar * 0.2, w * 0.15, bar * 0.8, C.mixc(tone('screen'), s.paper, 0.10 if i == 0 else 0.03), 8)
            C.rect(ctx, tx + w * 0.02, y + bar * 0.5, w * 0.08, bar * 0.18, C.alpha(s.paper, 0.4), 4)
        # file tree
        tx, ty, tw, th = A['tree']
        if tw > 0:
            C.rect(ctx, tx, ty, tw, th, C.mixc(tone('screen'), s.ink, 0.2))
            r = C.rnd(4)
            for i in range(int(th / (A['line_h'] * 1.1))):
                ind = r.choice((0, 1, 1, 2))
                yy = ty + 20 + i * A['line_h'] * 1.1
                sel = i == 4
                if sel:
                    C.rect(ctx, tx, yy - 4, tw, A['line_h'] * 0.9, C.alpha(s.primary, 0.25))
                C.rect(ctx, tx + 24 + ind * 24, yy + 6, 16, 16, C.alpha(s.accent if ind == 0 else s.soft, 0.8), 3)
                C.rect(ctx, tx + 50 + ind * 24, yy + 8, r.uniform(0.3, 0.55) * tw, 12, C.alpha(s.paper, 0.45), 4)
        # editor: code that scrolls slowly, two lines that go wrong with the dial
        ex, ey, ew, eh = A['editor']
        lh = A['line_h']
        with C.clip(ctx, lambda: ctx.rectangle(ex, ey, ew, eh)):
            if not o.get('blank_editor'):
                _bars(ctx, ex, ey + 10, ew, lh, 16, t, 3, dial, red_rows=(6, 7, 11), scroll=t * 0.25)
            # the current line and the blinking cursor
            cx, cy = A['cursor']
            C.rect(ctx, ex, cy - lh * 0.1, ew, lh, C.alpha(s.paper, 0.05))
            on = C.smooth(C.clamp(0.6 + 2.5 * math.sin(C.TAU * t * 1.6)))
            C.rect(ctx, cx, cy, 5, lh * 0.8, C.alpha(s.paper, on))
        # terminal: a log that grows; red lines take over as the dial goes up
        tx, ty, tw, th = A['terminal']
        red = C.smooth(C.clamp(dial * 1.3))
        C.rect(ctx, tx, ty, tw, th, C.mixc(C.mixc(tone('screen'), s.ink, 0.45), tone('alarm'), 0.18 * red))
        C.rect(ctx, tx, ty, tw, 4, C.alpha(s.paper, 0.15))
        tl = lh * 0.8
        rows = int(th / tl) - 1
        pos = rows * 0.6 + t * 2.2                      # the log keeps growing and scrolls up, smoothly
        scroll = max(0.0, pos - rows)
        with C.clip(ctx, lambda: ctx.rectangle(tx, ty, tw, th)):
            if not o.get('blank_terminal'):
                for n in range(int(scroll), int(pos) + 1):
                    rr = C.rnd(90 + n)
                    yy = ty + 14 + (n - scroll) * tl
                    fade = C.clamp((pos - n) * 2.5)     # the newest line types in over a few frames
                    hot = C.clamp((red * 0.9 - rr.random()) / 0.12) if n > rows * 0.3 else 0.0   # turns red, eased
                    ln = rr.uniform(0.2, 0.75)
                    C.rect(ctx, tx + 20, yy + tl * 0.25, tl * 0.5, tl * 0.5, C.alpha(C.mixc(s.secondary, tone('alarm'), hot), 0.9 * fade), 3)
                    C.rect(ctx, tx + 20 + tl, yy + tl * 0.25, tw * ln * C.smooth(fade), tl * 0.45,
                           C.alpha(C.mixc(s.paper, tone('alarm'), hot), (0.4 + 0.35 * hot) * fade), 4)


def front(ctx, t, dial=0.0, **o):
    """nothing in front: the window is the whole picture"""
    return None
