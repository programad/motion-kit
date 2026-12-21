"""Phone screen: a big phone held up in front of a soft, out-of-focus room, its screen a chat.

The film writes its own words: messages in `bubbles`, a prompt in `dialog` with its two buttons `yes` and `no`.
dial 0: a quiet chat. dial 1: notifications pile down from the top and the phone buzzes. `dialog=k` (0..1) dims
the chat and raises a two-button prompt (`lines=True` fills it with grey stand-in lines). Anchors: phone, screen,
bubbles (list of boxes), dialog, yes, no, banner_y.
"""
import math
from motionkit import core as C, look
from motionkit.scenes import tone, fit, landscape, come

SHEET = {'insert': {'dialog': 1.0, 'lines': True}}      # the review sheet shows the prompt in the insert framing


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        ph = H * 0.9
        pw = ph * 0.49
        px, py = W * 0.5 - pw / 2, H * 0.05
    else:
        pw = W * 0.82
        ph = pw / 0.49
        ph = min(ph, H * 0.88)
        px, py = W / 2 - pw / 2, H * 0.06
    b = pw * 0.05
    scr = (px + b, py + b, pw - 2 * b, ph - 2 * b)
    sx, sy, sw, sh = scr
    bubbles = []
    for i in range(5):
        mine = i % 2 == 1
        bw = sw * (0.62 if mine else 0.7)
        bubbles.append((sx + (sw - bw - sw * 0.05 if mine else sw * 0.05), sy + sh * (0.16 + i * 0.15), bw, sh * 0.11))
    dw, dh = sw * 0.84, sh * 0.34
    dx, dy = sx + (sw - dw) / 2, sy + sh * 0.33
    bw2 = (dw - dw * 0.12) / 2
    return {'phone': (px, py, pw, ph), 'screen': scr, 'bubbles': bubbles, 'dialog': (dx, dy, dw, dh),
            'yes': (dx + dw * 0.04, dy + dh * 0.68, bw2, dh * 0.24), 'no': (dx + dw * 0.08 + bw2, dy + dh * 0.68, bw2, dh * 0.24),
            'banner_y': sy + sh * 0.06}


def framings():
    """camera keys: wide (the phone in the room), close (the screen), insert (the dialog)"""
    A = layout()
    sx, sy, sw, sh = A['screen']
    dx, dy, dw, dh = A['dialog']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'close': fit(min(C.W / sw, C.H / sh) * 0.95 if landscape() else 1.12, sx + sw / 2, sy + sh * 0.45),
            'insert': fit(min(C.W / dw, C.H / dh) * 0.85, dx + dw / 2, dy + dh / 2)}


def _buzz(t, dial):
    """the phone's sideways shiver when a notification lands (only as the dial rises)"""
    if dial < 0.15:
        return 0.0
    ph = (t * 0.9) % 1
    return 6 * dial * math.sin(t * 90) * max(0.0, 1 - ph * 5)


def back(ctx, t, dial=0.0, dialog=0.0, **o):
    """the blurred room, the phone and its screen: status bar, chat bubbles, typing dots, notifications, the prompt"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, C.mixc(s.bg, tone('night'), 0.15))
        r = C.rnd(14)
        for i in range(14):                               # out-of-focus room lights drifting slowly
            x = r.uniform(0, W) + 30 * C.wob(t, r.uniform(0.03, 0.08), i)
            y = r.uniform(0, H) + 20 * C.wob(t, r.uniform(0.03, 0.08), i + 9)
            rad = r.uniform(0.05, 0.14) * max(W, H)
            C.circle(ctx, x, y, rad, C.alpha(s.col(('soft', 'secondary', 'accent', 'primary')[i % 4]), 0.16))
    px, py, pw, ph = A['phone']
    bz = _buzz(t, dial)
    with C.at(ctx, bz, 0, rot=0.004 * C.wob(t, 0.15)):
        look.block(ctx, lambda: C.rrect(ctx, px, py, pw, ph, pw * 0.13), s.ink)
        sx, sy, sw, sh = A['screen']
        scr = C.mixc(s.paper, s.bg, 0.4)
        with C.clip(ctx, lambda: C.rrect(ctx, sx, sy, sw, sh, pw * 0.1)):
            C.rect(ctx, sx, sy, sw, sh, scr)
            # status bar and the chat header
            C.rect(ctx, sx + sw * 0.08, sy + sh * 0.02, sw * 0.12, sh * 0.012, C.alpha(s.ink, 0.6), 4)
            C.rect(ctx, sx + sw * 0.78, sy + sh * 0.02, sw * 0.12, sh * 0.014, C.alpha(s.ink, 0.6), 4)
            C.rect(ctx, sx, sy + sh * 0.055, sw, sh * 0.075, C.mixc(scr, s.ink, 0.06))
            C.circle(ctx, sx + sw * 0.13, sy + sh * 0.092, sh * 0.026, s.primary)
            C.rect(ctx, sx + sw * 0.22, sy + sh * 0.083, sw * 0.32, sh * 0.018, C.alpha(s.ink, 0.6), 5)
            # bubbles: theirs on the left, mine on the right
            if not o.get('blank_chat'):
                for i, (bx, by, bw, bh) in enumerate(A['bubbles']):
                    mine = i % 2 == 1
                    look.block(ctx, lambda bx=bx, by=by, bw=bw, bh=bh: C.rrect(ctx, bx, by, bw, bh, bh * 0.35),
                               'primary' if mine else 'paper', shadow=False, lw=3)
                    col = C.alpha(s.paper if mine else s.ink, 0.5)
                    for k in range(2):
                        C.rect(ctx, bx + bw * 0.08, by + bh * (0.25 + k * 0.32), bw * (0.8 - 0.3 * k), bh * 0.16, col, 5)
                # typing dots under the last bubble
                ty = A['bubbles'][-1][1] + A['bubbles'][-1][3] + sh * 0.04
                for k in range(3):
                    a = 0.3 + 0.7 * max(0, math.sin(t * 6 - k * 0.8))
                    C.circle(ctx, sx + sw * (0.1 + k * 0.05), ty, sh * 0.009, C.alpha(s.ink, a))
            # notifications fall in from the top as the dial rises, newest on top
            arr = [come(C.clamp(dial), (i + 0.2) / 6, 0.08) for i in range(6)]
            shade = sum(arr)                              # the chat goes pale under them, so no scrap of it shows between two
            if shade > 0.001:
                sb = A['banner_y'] + shade * sh * 0.077
                with C.clip(ctx, lambda: ctx.rectangle(sx, sy + sh * 0.055, sw, max(1.0, sb - sy - sh * 0.055))):
                    C.rect(ctx, sx, sy + sh * 0.055, sw, sh, C.alpha(C.mixc(scr, s.ink, 0.06), C.clamp(shade)))
            for i in range(6):                            # each new one pushes the older ones down, smoothly
                if arr[i] <= 0.001:
                    continue
                k = C.out_back(arr[i])
                slot = sum(C.smooth(a) for a in arr[i + 1:])
                nh = sh * 0.065
                y = A['banner_y'] + slot * (nh + sh * 0.012) - (1 - k) * nh * 2
                look.block(ctx, lambda y=y, nh=nh: C.rrect(ctx, sx + sw * 0.04, y, sw * 0.92, nh, nh * 0.3),
                           C.mixc(s.paper, s.soft, 0.2), shadow=True)
                C.circle(ctx, sx + sw * 0.1, y + nh / 2, nh * 0.26, s.col(('accent', 'secondary', 'primary')[i % 3]))
                C.rect(ctx, sx + sw * 0.18, y + nh * 0.28, sw * 0.4, nh * 0.16, C.alpha(s.ink, 0.6), 4)
                C.rect(ctx, sx + sw * 0.18, y + nh * 0.56, sw * 0.6, nh * 0.13, C.alpha(s.ink, 0.35), 4)
            # the prompt, over a dimmed chat
            if dialog > 0.01:
                C.rect(ctx, sx, sy, sw, sh, C.alpha(s.ink, 0.45 * C.clamp(dialog)))
                k = C.out_back(C.clamp(dialog))
                dx, dy, dw, dh = A['dialog']
                with C.at(ctx, dx + dw / 2, dy + dh / 2, scale=0.6 + 0.4 * k):
                    C.group(ctx, lambda: _dialog(ctx, A, dx, dy, dw, dh, o.get('lines')), C.clamp(dialog * 2))
        # the camera notch
        C.rect(ctx, px + pw * 0.4, py + pw * 0.035, pw * 0.2, pw * 0.04, s.ink, pw * 0.02)


def _dialog(ctx, A, dx, dy, dw, dh, lines=False):
    """the prompt card itself: an icon and the two buttons (their words come from the film; lines=True draws grey stand-ins)"""
    s = look.S()
    ctx.translate(-(dx + dw / 2), -(dy + dh / 2))
    look.card(ctx, dx, dy, dw, dh, 'paper', tag='dialog')
    C.circle(ctx, dx + dw / 2, dy + dh * 0.18, dh * 0.09, s.accent)
    if lines:
        C.rect(ctx, dx + dw * 0.2, dy + dh * 0.34, dw * 0.6, dh * 0.07, C.alpha(s.ink, 0.6), 6)
        C.rect(ctx, dx + dw * 0.28, dy + dh * 0.47, dw * 0.44, dh * 0.05, C.alpha(s.ink, 0.35), 6)
    for name, col in (('yes', 'primary'), ('no', 'soft')):
        bx, by, bw, bh = A[name]
        look.block(ctx, lambda bx=bx, by=by, bw=bw, bh=bh: C.rrect(ctx, bx, by, bw, bh, bh / 2), col, shadow=False)


def front(ctx, t, dial=0.0, **o):
    """nothing in front: a hand or a thumb, if any, is the film's"""
    return None
