"""Launch button: a control room, a console across the front of it, and on the console one big button under a guard.

The film stands whoever presses it on `operator` (feet, behind the console), brings their hand down on `hand` (the
middle of the button's cap; `hand(dial)` follows the cap as it sinks) and writes its countdown into `countdown` (the
big display on the wall) or `readout` (the small one on the console); `label` is the blank plate on the button.
dial 0: the guard down over the button, the room calm, the lamps in the ok tone. dial 0.45: the guard open, the
button lit, the lamps amber. dial 0.7: the button pressed. dial 1: the beacons turning and the whole room flashing
in the alarm tone. The button is `props.push_button`; draw the hand after `front()` so it lies on the cap (with a
figure: `figure.arms_over`). Anchors: operator, hand, button, countdown (box), readout (box), label (box), floor,
person_h. Options: cover, press, flash (each 0..1, default they follow the dial).
"""
import math
from motionkit import core as C, look, props
from motionkit.scenes import tone, fit, landscape, glow

STANDINS = {'operator': 'stand'}
KY = 0.34                       # how much of a depth shows, seen from a little above (the button's own ellipses)
GUARD = (1.4, 2.8, 1.2)         # the guard in button radii: half its width, its depth, its height
HOUSING = (1.85, 0.2)           # the housing: half its side, its height
OPEN = math.pi / 2 + math.asin(HOUSING[1] / GUARD[2])      # open, the guard has tipped over the housing's edge onto the console


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        ph, base, deep, wf = H * 0.44, H * 0.975, H * 0.14, W * 0.56
        r = W * 0.04
        cnt = (W * 0.335, H * 0.062, W * 0.33, H * 0.225)       # narrow enough for a framing of its own above every head
        G = {'beacons': ((W * 0.262, H * 0.105), (W * 0.738, H * 0.105)), 'wall': H * 0.8,
             'side': ((W * 0.035, H * 0.25, W * 0.19, H * 0.19), (W * 0.775, H * 0.25, W * 0.19, H * 0.19)),
             'racks': ((W * 0.02, W * 0.2), (W * 0.78, W * 0.2)), 'rack_top': H * 0.54}
    else:
        ph, base, deep, wf = H * 0.3, H * 0.96, H * 0.085, W * 0.94
        r = W * 0.082
        cnt = (W * 0.25, H * 0.12, W * 0.5, H * 0.23)
        G = {'beacons': ((W * 0.115, H * 0.072), (W * 0.885, H * 0.072)), 'wall': H * 0.82,
             'side': ((W * 0.03, H * 0.17, W * 0.17, H * 0.13), (W * 0.8, H * 0.17, W * 0.17, H * 0.13)),
             'racks': ((W * 0.02, W * 0.3), (W * 0.68, W * 0.3)), 'rack_top': H * 0.47}
    cx = W / 2
    face = ph * 0.57                                        # the console is as high as a standing desk
    yf, yb = base - face, base - face - deep                # its top: the front edge and the back edge
    bx, by = cx, (yf + yb) / 2 - r * 0.2                    # the surface the button sits on: the housing's top
    rw, rh = r * 2.3, r * 1.15
    wide = landscape()
    G.update({'cx': cx, 'base': base, 'yf': yf, 'yb': yb, 'wf': wf, 'wb': wf * 0.9, 'r': r, 'by': by, 'duct': ph * 0.075,
              'gauges': (cx - r * (4.95 if wide else 4.3), yb + deep * 0.12, 2 if wide else 1),
              'toggles': (cx - r * (6.3 if wide else 5.35), r * (2.4 if wide else 1.6), 4 if wide else 3), 'key': cx + r * (2.75 if wide else 2.55)})
    rx = cx + r * (4.35 if wide else 3.55)
    return {'floor': base - deep, 'person_h': ph, 'operator': (cx, base - deep), 'button': (bx, by - r * 0.7),
            'hand': (bx, by - r * 0.7), 'countdown': cnt, 'readout': (rx - rw / 2, yb + deep * 0.12 - rh * 1.12, rw, rh),
            'label': (bx - r * 0.65, by - r * 0.098, r * 1.3, r * 0.34), '_': G}


def phases(dial, **o):
    """what the dial has done so far: (cover 0..1 open, press 0..1 down, flash 0..1); cover=, press=, flash= override each"""
    d = C.clamp(dial)
    return (C.clamp(o.get('cover', C.smooth(C.clamp((d - 0.1) / 0.32)))),
            C.clamp(o.get('press', C.smooth(C.clamp((d - 0.56) / 0.12)))),
            C.clamp(o.get('flash', C.smooth(C.clamp((d - 0.64) / 0.22)))))


def hand(dial=0.0, **o):
    """where the pressing hand lies at this dial: the middle of the button's cap, which sinks as it is pressed"""
    A = layout()
    x, y = A['hand']
    return x, y + phases(dial, **o)[1] * A['_']['r'] * 0.2


def framings():
    """camera keys: wide (the room), medium (the console and who stands at it), close (the button under its guard), insert (the countdown on the wall)"""
    A = layout()
    G = A['_']
    bx, by = A['button']
    r = G['r']
    x, y, w, h = A['countdown']
    clear = A['operator'][1] - A['person_h'] * 1.025        # the insert ends above the head of whoever stands at the console
    if landscape():
        return {'wide': (1.0, C.W / 2, C.H / 2), 'medium': fit(1.5, G['cx'], C.H),
                'close': fit(min(C.W / (r * 9.5), C.H / (r * 6.2)), bx, by - r * 0.5),
                'insert': fit(C.H / clear, x + w / 2, clear / 2)}
    return {'wide': (1.0, C.W / 2, C.H / 2), 'medium': fit(1.7, G['cx'], C.H),
            'close': fit(2.2, bx - r * 0.2, by - r * 1.2),
            'insert': fit(C.H / clear, x + w / 2, clear / 2)}


def _pt(G, X, Y, Z):
    """a point over the button's surface to the screen: X right, Y away from the camera, Z up (far things a little narrower)"""
    return G['cx'] + X * (1 - 0.05 * Y / (3 * G['r'])), G['by'] - Z - Y * KY


def _lamp(ctx, x, y, rr, col, on):
    """a small dome lamp standing on a panel: its socket, the dome, a highlight, its glow"""
    s = look.S()
    C.circle(ctx, x, y + rr * 0.25, rr * 1.25, C.mixc(s.ink, s.muted, 0.25))
    C.circle(ctx, x, y, rr, C.mixc(C.mixc(col, s.ink, 0.55), C.mixc(col, s.paper, 0.15), on))
    C.circle(ctx, x - rr * 0.3, y - rr * 0.3, rr * 0.3, C.alpha(s.paper, 0.25 + 0.3 * on))
    glow(ctx, x, y, rr * 3.2, col, 0.4 * on)


def _trace(ctx, x, y, w, h, t, col, kind, seed, shake=0.0):
    """what a side screen shows, without a word: a line that keeps drawing itself, or levels that breathe"""
    s = look.S()
    if kind == 'line':
        pts = [(x + w * (0.06 + 0.88 * i / 28), y + h * (0.5 - (0.2 + 0.14 * shake) * C.noise1(i * 0.3 + t * (0.4 + 0.0 * shake), seed)
                                                              - 0.1 * shake * math.sin(t * 9 + i))) for i in range(29)]
        for k in (0.25, 0.5, 0.75):
            C.rect(ctx, x + w * 0.05, y + h * k, w * 0.9, 2, C.alpha(s.paper, 0.1))
        C.line(ctx, pts, C.mixc(col, s.paper, 0.25), min(w, h) * 0.035)
        C.circle(ctx, *pts[-1], min(w, h) * 0.05, s.paper)
    else:
        n = 7
        r = C.rnd(seed)
        for i in range(n):
            v = C.clamp(0.25 + 0.5 * r.random() + 0.12 * math.sin(t * 0.9 + i * 1.9) + 0.2 * shake * math.sin(t * 8 + i * 2.2))
            cells = 6
            for j in range(cells):
                lit = C.smooth(C.clamp((v * cells - j) * 1.5))
                C.rect(ctx, x + w * (0.08 + 0.84 * i / n), y + h * (0.86 - 0.13 * j) - h * 0.09, w * 0.84 / n * 0.7, h * 0.09,
                       C.mixc(C.alpha(s.paper, 0.08), C.alpha(col, 0.9), lit), 2)


def back(ctx, t, dial=0.0, **o):
    """the control room behind whoever presses: the wall and its big display, the side screens, the racks, the beacons, the floor"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    cover, press, flash = phases(dial, **o)
    ph, cx = A['person_h'], G['cx']
    wy = G['wall']
    night = C.shade(tone('night'), -0.5)
    wall = C.mixc(C.mixc(tone('wall'), tone('night'), 0.62), s.ink, 0.12)
    dark = C.mixc(s.ink, s.muted, 0.22)
    alarm, ok = tone('alarm'), tone('ok')
    mood = C.mixc(C.mixc(ok, s.accent, cover), alarm, flash)        # the colour every lamp in the room has now
    sweep = 0.5 + 0.5 * math.cos(t * 4.2)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, wall)
        ctx.set_source(C.lgrad(0, 0, 0, wy, [(0, C.alpha(night, 0.5)), (1, C.alpha(night, 0.05))]))
        ctx.rectangle(-300, -300, W + 600, wy + 300); ctx.fill()
        for k in range(-12, 13):                               # wall panels, a rail at hand height
            C.rect(ctx, cx + (k + 0.5) * ph * 0.5 - 2, -300, 4, wy + 300, C.alpha(s.ink, 0.1))
        C.rect(ctx, -300, wy - ph * 0.5, W + 600, ph * 0.02, C.alpha(s.paper, 0.06))
        dh = G['duct']                                         # down-lights under the duct wash the wall in scallops
        for k in range(-7, 8):
            ctx.save(); ctx.translate(cx + k * ph * 0.5, dh); ctx.scale(1, 1.9)
            glow(ctx, 0, 0, ph * 0.36, C.mixc(s.paper, mood, 0.45), (0.1 + 0.05 * cover) * (0.92 + 0.08 * C.wob(t, 0.23 + 0.01 * k)))
            ctx.restore()
        C.rect(ctx, -300, -300, W + 600, dh + 300, C.mixc(dark, tone('metal'), 0.16))                  # the duct along the ceiling
        C.rect(ctx, -300, dh - ph * 0.012, W + 600, ph * 0.012, C.alpha(s.paper, 0.1))
        for k in range(-7, 8):
            C.rect(ctx, cx + (k + 0.5) * ph * 0.5 - ph * 0.012, -300, ph * 0.024, dh + 300, C.alpha(s.ink, 0.28))
            C.rect(ctx, cx + k * ph * 0.5 - ph * 0.03, dh, ph * 0.06, ph * 0.014, C.mixc(s.paper, mood, 0.35))
        # the floor: dark tiles running to the wall, a skirting
        C.rect(ctx, -300, wy, W + 600, H - wy + 300, C.mixc(C.mixc(tone('floor'), tone('night'), 0.5), s.ink, 0.25))
        for k in range(-16, 17):
            C.line(ctx, [(cx + k * ph * 0.3, wy), (cx + k * ph * 0.3 * 2.2, H + 60)], C.alpha(s.ink, 0.16), 3)
        for k in range(1, 5):
            yy = wy + (H - wy) * (k / 4.6) ** 1.6
            C.line(ctx, [(-300, yy), (W + 300, yy)], C.alpha(s.ink, 0.16), 3)
        C.rect(ctx, -300, wy - ph * 0.03, W + 600, ph * 0.03, C.mixc(wall, s.ink, 0.35))
    # the racks along the wall, their lights blinking, and the screens above them
    r = C.rnd(12)
    for q, (x0, w) in enumerate(G['racks']):
        top = G['rack_top']
        n = 2 if landscape() else 2
        for i in range(n):
            bx_, bw = x0 + w * i / n + w * 0.02, w / n - w * 0.04
            C.soft_shadow(ctx, bx_ + bw / 2, wy, bw * 0.6, ph * 0.03, 0.3)
            look.block(ctx, lambda bx_=bx_, bw=bw: C.rrect(ctx, bx_, top, bw, wy - top, ph * 0.012), C.mixc(dark, tone('metal'), 0.1), shadow=False)
            rows = 7
            for j in range(rows):
                yy = top + (wy - top) * (0.06 + 0.88 * j / rows)
                hh = (wy - top) * 0.88 / rows * 0.7
                C.rect(ctx, bx_ + bw * 0.08, yy, bw * 0.84, hh, C.mixc(dark, s.ink, 0.45), 3)
                for k in range(3):
                    v = r.random()
                    col = C.mixc(C.mixc(ok, s.accent, C.smooth(C.clamp((cover * 0.6 - v) / 0.1))), alarm, C.smooth(C.clamp((flash * 0.9 - v) / 0.1)))
                    on = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * r.uniform(1.5, 4.0) + r.uniform(0, 6)))
                    C.circle(ctx, bx_ + bw * (0.16 + 0.1 * k), yy + hh / 2, max(hh * 0.2, 2.5), C.alpha(col, on))
                C.rect(ctx, bx_ + bw * 0.5, yy + hh * 0.35, bw * 0.36, hh * 0.3, C.alpha(s.paper, 0.08), 2)
    for q, (x, y, w, h) in enumerate(G['side']):
        b = ph * 0.018
        look.block(ctx, lambda x=x, y=y, w=w, h=h, b=b: C.rrect(ctx, x - b, y - b, w + 2 * b, h + 2 * b, b * 1.3), dark, shadow=False)
        C.rect(ctx, x, y, w, h, C.mixc(C.mixc(tone('screen'), s.ink, 0.2), mood, 0.16), b * 0.4)
        with C.clip(ctx, lambda x=x, y=y, w=w, h=h: ctx.rectangle(x, y, w, h)):
            _trace(ctx, x, y, w, h, t, mood, ('line', 'levels')[q], 5 + q, shake=flash)
        glow(ctx, x + w / 2, y + h / 2, w * 0.9, mood, 0.14 + 0.1 * flash * sweep)
    if flash > 0.004:                                          # the beacons' beams go round the room: two soft lobes each,
        for q, (ex, ey) in enumerate(G['beacons']):            # long when they point along the wall, short when they point at us
            for sg in (0, math.pi):
                a = t * 4.2 + q * math.pi + sg
                ln = max(W, H) * (0.12 + 0.3 * abs(math.cos(a)))
                dx = math.copysign(1.0, math.cos(a))
                ctx.save(); ctx.translate(ex + dx * ln * 0.8, ey + ln * 0.12); ctx.scale(1, 0.24 + 0.1 * abs(math.sin(a)))
                glow(ctx, 0, 0, ln, alarm, 0.34 * flash)
                ctx.restore()
    # the big display: a frame on two brackets, blank glass for the film's countdown, brighter as the moment comes
    x, y, w, h = A['countdown']
    b = ph * 0.03
    live = 0.25 + 0.35 * cover + 0.4 * flash
    glow(ctx, x + w / 2, y + h / 2, w * 0.8, mood, 0.16 * live * (0.9 + 0.1 * C.wob(t, 0.3)) + 0.12 * flash * sweep)
    for q in (0.2, 0.8):
        C.rect(ctx, x + w * q - b * 0.4, y + h, b * 0.8, b * 1.6, dark)
    look.block(ctx, lambda: C.rrect(ctx, x - b, y - b, w + 2 * b, h + 2 * b, b * 1.1), dark, shadow=False)
    C.rect(ctx, x, y, w, h, C.mixc(C.mixc(tone('screen'), s.ink, 0.3), mood, 0.1 + 0.14 * live), b * 0.35)
    with C.clip(ctx, lambda: ctx.rectangle(x, y, w, h)):
        ctx.set_source(C.lgrad(x, y, x, y + h, [(0, C.alpha(s.paper, 0.07)), (0.5, C.alpha(s.paper, 0.0))])); ctx.paint()
        sy = y + h * ((t * 0.11) % 1.3 - 0.15)                 # a slow line of light going down the idle glass
        C.rect(ctx, x, sy, w, h * 0.05, C.alpha(s.paper, 0.05))
    for q in range(5):                                         # the lamps under the display come on one by one toward the press
        k = C.smooth(C.clamp((C.clamp(dial) * 1.5 - 0.1 - q * 0.13) * 8))
        _lamp(ctx, x + w * (0.3 + 0.1 * q), y + h + b * 2.6, ph * 0.016, mood, 0.15 + 0.85 * k * (0.75 + 0.25 * math.sin(t * 2.4 + q)))
    # the beacons: a lamp on a bracket each side of the display; they turn and throw their light when the button is down
    for q, (ex, ey) in enumerate(G['beacons']):
        rr = ph * 0.05
        k = flash * (sweep if q == 0 else 1 - sweep)
        C.rect(ctx, ex - rr * 0.2, G['duct'] - 2, rr * 0.4, ey - rr * 0.9 - G['duct'] + 4, dark)
        if flash > 0.004:
            glow(ctx, ex, ey, ph * 0.7, alarm, 0.55 * k + 0.15 * flash)
        look.block(ctx, lambda ex=ex, ey=ey, rr=rr: C.rrect(ctx, ex - rr * 1.25, ey - rr * 0.95, rr * 2.5, rr * 0.5, rr * 0.15), dark, shadow=False)
        look.block(ctx, lambda ex=ex, ey=ey, rr=rr: (ctx.arc(ex, ey - rr * 0.5, rr, 0, math.pi), ctx.close_path()),
                   C.mixc(C.mixc(alarm, s.ink, 0.5), C.mixc(alarm, s.paper, 0.25), 0.15 + 0.85 * k), shadow=False)
        C.circle(ctx, ex - rr * 0.35, ey - rr * 0.1, rr * 0.2, C.alpha(s.paper, 0.3))
    # the room's light: a pool on the floor behind the console, then the flash over everything
    with C.bleed():
        ctx.save(); ctx.translate(cx, G['base'] - (G['base'] - wy) * 0.6); ctx.scale(1, 0.2)
        glow(ctx, 0, 0, G['wf'] * 0.8, mood, 0.16 + 0.1 * cover)
        ctx.restore()
        if flash > 0.004:
            C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(alarm, flash * (0.08 + 0.13 * sweep)))


def _guard(ctx, G, phi, part, lit):
    """the guard over the button: a clear box hinged along its left edge, turned phi open (it swings clear of whoever
    stands behind, and comes to rest standing on the console beside the housing); part 'behind' draws its far side,
    'front' the rest"""
    s = look.S()
    r = G['r']
    w2, dc, hc = r * GUARD[0], r * GUARD[1], r * GUARD[2]
    cs, sn = math.cos(phi), math.sin(phi)

    def P(Xl, Y, Z):
        """a point of the guard, turned phi about its hinge, on the screen"""
        return _pt(G, Xl * cs - Z * sn - w2, Y, Xl * sn + Z * cs)
    d2, wd = dc / 2, w2 * 2
    faces = {'back': [(0, d2, 0), (wd, d2, 0), (wd, d2, hc), (0, d2, hc)],
             'left': [(0, -d2, 0), (0, d2, 0), (0, d2, hc), (0, -d2, hc)],
             'top': [(0, -d2, hc), (wd, -d2, hc), (wd, d2, hc), (0, d2, hc)],
             'right': [(wd, -d2, 0), (wd, d2, 0), (wd, d2, hc), (wd, -d2, hc)],
             'front': [(0, -d2, 0), (wd, -d2, 0), (wd, -d2, hc), (0, -d2, hc)]}
    glass = C.mixc(s.paper, tone('sky'), 0.45)
    rim = C.mixc(tone('metal'), s.paper, 0.45)
    mix2 = lambda a, b, k: (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
    for name in (('back',) if part == 'behind' else ('left', 'top', 'right', 'front')):
        q = [P(*v) for v in faces[name]]
        ctx.new_path(); C.poly(ctx, q); C.fill(ctx, C.alpha(glass, 0.12 + 0.05 * lit))
        if name in ('front', 'top'):                           # the shine of the glass: two slanted streaks that turn with it
            at = lambda u, v: mix2(mix2(q[0], q[1], u), mix2(q[3], q[2], u), v)
            for u0, u1 in ((0.1, 0.2), (0.25, 0.29)):
                ctx.new_path(); C.poly(ctx, [at(u0, 0.05), at(u1, 0.05), at(u1 + 0.14, 0.95), at(u0 + 0.14, 0.95)])
                C.fill(ctx, C.alpha(s.paper, 0.2))
        ctx.new_path(); C.poly(ctx, q); C.stroke(ctx, C.alpha(rim, 0.95), r * (0.07 if name == 'front' else 0.045))
    if part == 'front':                                        # the edge it closes on, and the tab to lift it by
        a, b = P(wd, -d2, 0), P(wd, d2, 0)
        C.line(ctx, [P(0, -d2, 0), a, b], s.accent, r * 0.1)
        m0, m1 = P(wd, -d2 * 0.25, 0), P(wd, d2 * 0.25, 0)
        t0, t1 = P(wd + r * 0.3, -d2 * 0.25, 0), P(wd + r * 0.3, d2 * 0.25, 0)
        look.block(ctx, lambda: C.poly(ctx, [m0, m1, t1, t0]), s.accent, shadow=False)


def front(ctx, t, dial=0.0, **o):
    """the console in front of whoever presses: its face and top, the gauges and the readout standing on it, the housing,
    the button and its guard, then the flash over all of it"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    cover, press, flash = phases(dial, **o)
    cx, base, yf, yb, wf, wb, r, by = (G[k] for k in ('cx', 'base', 'yf', 'yb', 'wf', 'wb', 'r', 'by'))
    ph = A['person_h']
    alarm, ok = tone('alarm'), tone('ok')
    mood = C.mixc(C.mixc(ok, s.accent, cover), alarm, flash)
    sweep = 0.5 + 0.5 * math.cos(t * 4.2)
    body = C.mixc(C.mixc(tone('metal'), s.ink, 0.62), s.primary, 0.1)
    top = C.mixc(body, s.paper, 0.16)
    dark = C.mixc(s.ink, s.muted, 0.22)
    # ---- the console: a shadow on the floor, the face with its doors and vents, the top seen from a little above
    with C.bleed():
        C.soft_shadow(ctx, cx, base, wf * 0.6, ph * 0.06, 0.45)
    face = [(cx - wf / 2, yf), (cx + wf / 2, yf), (cx + wf * 0.485, base), (cx - wf * 0.485, base)]
    look.block(ctx, lambda: C.poly(ctx, face), body, shadow=False)
    with C.clip(ctx, lambda: C.poly(ctx, face)):
        ctx.set_source(C.lgrad(0, yf, 0, base, [(0, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, 0.32))])); ctx.paint()
        fh = base - yf
        C.rect(ctx, cx - wf / 2, base - fh * 0.1, wf, fh * 0.1, C.alpha(s.ink, 0.3))                    # the kick plate
        for q in (-1, 1):                                      # a door each side: a panel, a handle, a row of lamps over it
            dx0 = cx + q * wf * 0.3
            C.rect(ctx, dx0 - wf * 0.15, yf + fh * 0.2, wf * 0.3, fh * 0.62, C.alpha(s.ink, 0.14), fh * 0.03)
            C.rect(ctx, dx0 - q * wf * 0.12 - fh * 0.012, yf + fh * 0.42, fh * 0.024, fh * 0.2, C.alpha(s.paper, 0.3), fh * 0.012)
            for k in range(5):
                on = C.mix(*(0.3 + 0.7 * C.smooth(C.clamp(0.5 + 1.3 * math.sin(t * (1.1 + 0.4 * k) * v + k * 1.7 + q))) for v in (1, 3)), C.clamp(flash))
                C.circle(ctx, dx0 + (k - 2) * wf * 0.045, yf + fh * 0.11, fh * 0.022, C.alpha(mood, on))
        vw = wf * 0.2                                          # the vent under the button
        C.rect(ctx, cx - vw / 2, yf + fh * 0.2, vw, fh * 0.62, C.alpha(s.ink, 0.28), fh * 0.03)
        for k in range(8):
            C.rect(ctx, cx - vw * 0.42, yf + fh * (0.26 + 0.066 * k), vw * 0.84, fh * 0.03, C.alpha(s.ink, 0.4), fh * 0.015)
        C.rect(ctx, cx - wf / 2, yf, wf, fh * 0.035, C.alpha(s.paper, 0.14))                            # the light the top's edge catches
    plane = [(cx - wb / 2, yb), (cx + wb / 2, yb), (cx + wf / 2, yf), (cx - wf / 2, yf)]
    look.block(ctx, lambda: C.poly(ctx, plane), top, shadow=False)
    with C.clip(ctx, lambda: C.poly(ctx, plane)):
        ctx.set_source(C.lgrad(0, yb, 0, yf, [(0, C.alpha(s.ink, 0.22)), (1, C.alpha(s.ink, 0.0))])); ctx.paint()
        ctx.save(); ctx.translate(cx, by); ctx.scale(1, KY)       # the button's light on the top
        glow(ctx, 0, 0, r * 5.5, mood, 0.22 + 0.2 * cover + 0.25 * flash * sweep)
        ctx.restore()
    dz = yf - yb
    # ---- standing at the back of the top: three gauges on the left, the small readout on the right
    gx, gy, gn = G['gauges']
    gh = r * 1.25
    gw = gh * (0.2 + 0.9 * gn)
    C.soft_shadow(ctx, gx, gy + r * 0.05, gw * 0.56, r * 0.14, 0.35)
    look.block(ctx, lambda: C.rrect(ctx, gx - gw / 2, gy - gh, gw, gh, r * 0.12), dark, shadow=False)
    for k in range(gn):
        qx, qy, qr = gx + (k - (gn - 1) / 2) * gh * 0.9, gy - gh * 0.5, gh * 0.36
        C.circle(ctx, qx, qy, qr, C.mixc(tone('screen'), s.ink, 0.1))
        ctx.new_path(); ctx.arc(qx, qy, qr * 0.78, math.pi * 0.8, math.pi * 2.2); C.stroke(ctx, C.alpha(s.paper, 0.3), qr * 0.1)
        ctx.new_path(); ctx.arc(qx, qy, qr * 0.78, math.pi * 1.85, math.pi * 2.2); C.stroke(ctx, alarm, qr * 0.12)
        v = C.clamp((0.18, 0.3)[k] + (0.75, 0.6)[k] * C.smooth(C.clamp(dial * 1.25 - 0.1 * k)) + 0.025 * math.sin(t * (2.1 + k) + k))
        a = math.pi * (0.8 + 1.4 * v)
        C.line(ctx, [(qx, qy), (qx + math.cos(a) * qr * 0.7, qy + math.sin(a) * qr * 0.7)], C.mixc(s.paper, mood, 0.3), qr * 0.1)
        C.circle(ctx, qx, qy, qr * 0.13, s.paper)
    x, y, w, h = A['readout']
    C.soft_shadow(ctx, x + w / 2, y + h * 1.14, w * 0.62, r * 0.14, 0.35)
    look.block(ctx, lambda: C.rrect(ctx, x - r * 0.14, y - r * 0.14, w + r * 0.28, h * 1.12 + r * 0.14, r * 0.12), dark, shadow=False)
    C.rect(ctx, x, y, w, h, C.mixc(C.mixc(tone('screen'), s.ink, 0.25), mood, 0.2 + 0.15 * flash * sweep), r * 0.06)
    C.rect(ctx, x + w * 0.1, y + h * 0.62, w * 0.09, h * 0.12,   # a cursor waiting on the readout
           C.alpha(mood, 0.8 * C.smooth(C.clamp(0.6 + 2 * math.sin(C.TAU * t * 1.2)))))
    glow(ctx, x + w / 2, y + h / 2, w * 0.7, mood, 0.14)
    # ---- on the top, either side of the button: switches with their lamps, a key in its lock
    tx, tw, tn = G['toggles']
    for k in range(tn):
        px, py = tx + tw * (k + 0.5) / tn, yb + dz * 0.68
        up = C.smooth(C.clamp(cover * 1.25 * tn - k))           # the switches go up one after the other as the guard opens
        C.rect(ctx, px - r * 0.2, py - r * 0.08, r * 0.4, r * 0.24, dark, r * 0.06)
        tip = (px, py + r * 0.02 - r * 0.44 * up)
        C.line(ctx, [(px, py + r * 0.04), tip], C.mixc(tone('metal'), s.paper, 0.3), r * 0.1)
        C.circle(ctx, *tip, r * 0.09, s.paper)
        on = 0.3 + 0.7 * C.smooth(C.clamp(0.5 + 1.3 * math.sin(t * (1.3 + 0.35 * k) + k * 2.2)))
        _lamp(ctx, px, py - r * 0.78, r * 0.1, mood, C.mix(0.12, on, up))
    kx, ky = G['key'], yb + dz * 0.66
    look.block(ctx, lambda: C.oval(ctx, kx, ky, r * 0.36, r * 0.36 * KY * 1.3), C.mixc(tone('metal'), s.paper, 0.2), shadow=False)
    C.rect(ctx, kx - r * 0.06, ky - r * 0.52, r * 0.12, r * 0.5, C.mixc(tone('metal'), s.paper, 0.4), r * 0.03)
    look.block(ctx, lambda: C.oval(ctx, kx + r * 0.16 * cover, ky - r * 0.62, r * (0.22 - 0.1 * cover), r * 0.2), s.accent, shadow=False)
    for k in range(2):
        _lamp(ctx, kx + r * (0.9 + 0.5 * k), ky - r * 0.1, r * 0.1, mood, (0.2 + 0.8 * cover) if k == 0 else (0.15 + 0.85 * flash * sweep))
    # ---- the housing: a low block with warning stripes round its top, the hinge along its left side
    hw, hd, hz = r * HOUSING[0], r * HOUSING[0], r * HOUSING[1]
    ht = [_pt(G, -hw, hd, 0), _pt(G, hw, hd, 0), _pt(G, hw, -hd, 0), _pt(G, -hw, -hd, 0)]
    hb = [(ht[3][0], ht[3][1] + hz), (ht[2][0], ht[2][1] + hz)]
    C.soft_shadow(ctx, cx, hb[0][1] + r * 0.02, hw * 1.15, r * 0.2, 0.4)
    look.block(ctx, lambda: C.poly(ctx, [ht[0], ht[1], ht[2], hb[1], hb[0], ht[3]]), C.mixc(dark, tone('metal'), 0.12), shadow=False)
    with C.clip(ctx, lambda: C.poly(ctx, ht)):
        C.rect(ctx, ht[3][0] - 5, ht[0][1] - 5, ht[2][0] - ht[3][0] + 10, ht[3][1] - ht[0][1] + 10, s.accent)
        step = r * 0.42
        for k in range(-8, int(hw * 2 / step) + 12):
            x0 = ht[3][0] + k * step
            C.poly(ctx, [(x0, ht[3][1] + 4), (x0 + step * 0.5, ht[3][1] + 4), (x0 + step * 0.5 + r * 1.4, ht[0][1] - 4), (x0 + r * 1.4, ht[0][1] - 4)])
            C.fill(ctx, C.mixc(s.ink, s.muted, 0.1))
        g2 = r * (GUARD[0] + 0.04)                              # the plate the guard closes on
        ctx.new_path(); C.poly(ctx, [_pt(G, -g2, g2, 0), _pt(G, g2, g2, 0), _pt(G, g2, -g2, 0), _pt(G, -g2, -g2, 0)])
        C.fill(ctx, C.mixc(dark, tone('metal'), 0.2))
    for q in (-0.9, 0.9):                                      # the hinge's two knuckles
        hx, hy = _pt(G, -r * GUARD[0], q * r * 0.85, 0)
        C.rect(ctx, hx - r * 0.14, hy - r * 0.16, r * 0.28, r * 0.24, C.mixc(tone('metal'), s.paper, 0.2), r * 0.08)
    phi = OPEN * cover
    lit = cover * (0.55 + 0.1 * math.sin(t * 2.0)) * (1 - press) + press * (0.75 + 0.25 * sweep)
    _guard(ctx, G, phi, 'behind', lit)
    B = props.push_button(ctx, cx, by, r, press=press, col=alarm, glow=lit, plate=True)
    _guard(ctx, G, phi, 'front', lit)
    C.focus(ctx, *B['top'], r * 1.6, 'the launch button')
    # ---- the flash reaches what stands in front too
    if flash > 0.004:
        with C.bleed():
            C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(alarm, flash * (0.05 + 0.08 * sweep)))
