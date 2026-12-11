"""Social feed: a timeline column with one post in the middle (avatar, name, text, a picture, like and repost buttons).

The film writes its own words: the name in `name`, the post in `text`, a picture in `media`, the counts beside
`likes` and `reposts`. dial 0: a quiet feed. dial 1: the post goes viral: hearts float up off the like button, the
bell piles up badges, the like and repost buttons light. `media=False` hides the picture box. `scroll` (pixels) moves
the neighbouring posts. Anchors: column, post, avatar, avatar_r, name, text, media, actions, likes, reposts, bell.
"""
import math
from motionkit import core as C, look
from motionkit.scenes import tone, fit, landscape


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        col = (W * 0.29, -H * 0.05, W * 0.42, H * 1.1)
    else:
        col = (W * 0.04, -H * 0.05, W * 0.92, H * 1.1)
    cx, cy, cw, ch = col
    pad = cw * 0.05
    ph = H * (0.74 if landscape() else 0.5)
    post = (cx + pad * 0.5, H / 2 - ph / 2, cw - pad, ph)
    px, py, pw, phh = post
    ar = pw * 0.065
    av = (px + pad + ar, py + pad + ar)
    media = (px + pad, py + phh * 0.36, pw - 2 * pad, phh * 0.46)
    act_y = py + phh * 0.87
    return {'column': col, 'post': post, 'avatar': av, 'avatar_r': ar,
            'name': (av[0] + ar * 1.5, py + pad, pw * 0.6, ar * 2),
            'text': (px + pad, py + pad + ar * 2.4, pw - 2 * pad, phh * 0.36 - pad - ar * 2.4),
            'media': media, 'actions': (px + pad, act_y, pw - 2 * pad, phh * 0.1),
            'likes': (px + pad + pw * 0.33, act_y + phh * 0.05), 'reposts': (px + pad + pw * 0.62, act_y + phh * 0.05),
            'bell': ((cx - W * 0.08, H * 0.28) if landscape() else (cx + cw - W * 0.08, H * 0.04))}


def framings():
    """camera keys: wide (the feed), close (the post), insert (the picture in the post)"""
    A = layout()
    px, py, pw, ph = A['post']
    mx, my, mw, mh = A['media']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'close': fit(max(1.0, min(C.W / (pw * 1.15), C.H / (ph * 1.08))), px + pw / 2, py + ph / 2),
            'insert': fit(min(C.W / (mw * 1.15), C.H / (mh * 1.2)), mx + mw / 2, my + mh / 2)}


def _heart(ctx, x, y, s):
    C.heart_path(ctx, x, y, s)


def _icons(ctx, A, dial, t):
    s = look.S()
    ax, ay, aw, ah = A['actions']
    cy = ay + ah / 2
    sz = ah * 0.42
    lit = C.smooth(C.clamp(dial * 1.6))
    # comment, like, repost, share
    look.block(ctx, lambda: C.rrect(ctx, ax, cy - sz * 0.7, sz * 1.6, sz * 1.3, sz * 0.5), 'paper', shadow=False, lw=4)
    lx = A['likes'][0] - sz * 1.4
    look.block(ctx, lambda: _heart(ctx, lx, cy - sz * 0.1, sz * 1.1), C.mixc(s.paper, tone('alarm'), lit), shadow=False, lw=4)
    rx = A['reposts'][0] - sz * 1.4
    for d in (-1, 1):
        ctx.new_path(); ctx.arc(rx, cy, sz * 0.75, (0.2 if d > 0 else 1.2) * math.pi, (0.9 if d > 0 else 1.9) * math.pi)
        C.stroke(ctx, C.mixc(s.ink, tone('ok'), lit), sz * 0.22)
    look.block(ctx, lambda: C.poly(ctx, [(ax + aw - sz, cy + sz * 0.6), (ax + aw, cy - sz * 0.6), (ax + aw - sz * 1.8, cy)]), 'paper',
               shadow=False, lw=4)


def back(ctx, t, dial=0.0, media=True, scroll=0.0, **o):
    """the page behind, the feed column with its neighbouring posts, the middle post (words left to the film)"""
    A = layout()
    W, H = C.W, C.H
    s = look.S()
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, C.mixc(tone('wall'), s.secondary, 0.25))
        r = C.rnd(8)
        for i in range(18):                                             # little shapes floating up the backdrop
            bx = r.uniform(-100, W + 100)
            by = (r.uniform(0, H + 400) - t * r.uniform(15, 40)) % (H + 400) - 200
            C.circle(ctx, bx, by, r.uniform(8, 26), C.alpha(s.paper, 0.35))
    cx, cy, cw, ch = A['column']
    look.block(ctx, lambda: ctx.rectangle(cx, cy, cw, ch), 'paper')
    px, py, pw, ph = A['post']
    off = (scroll + t * 6) % (ph * 0.42)
    for j in (-2, -1, 1, 2):                                            # neighbouring posts, greyed lines
        ny = (py + ph + ph * 0.04 + (j - 1) * ph * 0.42 if j > 0 else py + j * ph * 0.42) - off
        look.block(ctx, lambda ny=ny: C.rrect(ctx, px, ny, pw, ph * 0.38, s.radius), C.mixc(s.paper, s.muted, 0.08), shadow=False, lw=3)
        C.circle(ctx, px + pw * 0.1, ny + ph * 0.08, pw * 0.045, C.alpha(s.muted, 0.6))
        for i in range(3):
            C.rect(ctx, px + pw * 0.2, ny + ph * (0.06 + i * 0.06), pw * (0.6 - 0.15 * i), ph * 0.025, C.alpha(s.muted, 0.45), 4)
    # the post
    look.block(ctx, lambda: C.rrect(ctx, px, py, pw, ph, s.radius), 'paper')
    C.log_box(ctx, px, py, pw, ph, 'post')
    ax, ay = A['avatar']
    look.block(ctx, lambda: ctx.arc(ax, ay, A['avatar_r'], 0, C.TAU), 'accent', shadow=False, lw=4)
    if media:
        mx, my, mw, mh = A['media']
        look.block(ctx, lambda: C.rrect(ctx, mx, my, mw, mh, s.radius * 0.6), C.mixc(s.paper, s.muted, 0.18), shadow=False, lw=4)
    _icons(ctx, A, dial, t)
    # hearts float up off the like button as the dial rises
    n = int(18 * C.smooth(dial))
    lx, ly = A['likes']
    r = C.rnd(21)
    for i in range(n):
        u = (t * r.uniform(0.25, 0.5) + r.random()) % 1.0
        hx = lx - pw * 0.05 + r.uniform(-pw * 0.08, pw * 0.08) + 20 * math.sin(u * 6 + i)
        hy = ly - u * ph * 0.7
        a = math.sin(math.pi * u)
        C.group(ctx, lambda hx=hx, hy=hy, i=i: look.block(ctx, lambda: _heart(ctx, hx, hy, 26 + (i % 3) * 8), tone('alarm'), shadow=False, lw=3), a)
    # the bell with its badge
    bx, by = A['bell']
    sw = 0.25 * C.smooth(dial) * math.sin(t * 9)
    with C.at(ctx, bx, by, rot=sw):
        look.block(ctx, lambda: C.poly(ctx, [(-34, 30), (-26, -14), (0, -38), (26, -14), (34, 30)]), 'accent', shadow=False, lw=4)
        look.block(ctx, lambda: ctx.arc(0, 38, 10, 0, C.TAU), 'accent', shadow=False, lw=4)
    if dial > 0.02:
        C.group(ctx, lambda: look.block(ctx, lambda: ctx.arc(bx + 32, by - 30, 12 + 10 * C.smooth(dial), 0, C.TAU), tone('alarm'), shadow=False, lw=3),
                C.smooth(C.clamp(dial * 4)))


def front(ctx, t, dial=0.0, **o):
    """nothing stands in front of the feed"""
    return None
