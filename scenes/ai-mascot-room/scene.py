"""AI mascot room: the room where an AI lives as a character: a round stand under a spot of light in an arched
alcove, a ring of light on the wall behind it, screens of every size around it, a shelf, a desk with a laptop.

The film brings its own mascot (`motionkit/mascots.py`, `robots.py`) and stands it on `stand` (feet, on the stand's
top), hovers it over `float` (the low point of a floating body) or puts its face on `screen` (the big screen's box);
a person who talks to it stands on `visitor` (feet). dial 0: asleep: the room dark, one standby light breathing on
the stand. dial 1: fully awake: every screen on, the ring, the spot and the string of lights lit, the room lit by
them. Anchors: stand, float, visitor, screen (box), alcove (box), floor, person_h. `screens(dial)` gives every
screen's box and how far it is on. Options: spot (0..1, default follows the dial), blank_screen=True (the big screen
lights up empty, for the film's own picture), blank=True (every screen does).
"""
import math
from motionkit import core as C, look, props
from motionkit import widgets as Wd
from motionkit.scenes import tone, fit, landscape, glow

STANDINS = {'stand': 'stand'}
# every screen: (name, kind of picture, its colour, the dial at which it wakes); the big one is 'main'
WAKE = (('l4', 'dots', 'accent', 0.08), ('r2', 'line', 'glow', 0.16), ('l2', 'code', 'soft', 0.24),
        ('r3', 'bars', 'primary', 0.32), ('main', 'orb', 'glow', 0.42), ('l3', 'radar', 'glow', 0.54),
        ('l1', 'wave', 'accent', 0.64))
STEP = 0.07                     # how much of the dial one screen takes to come on


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        fl, ph, cx = H * 0.75, H * 0.36, W * 0.5
        sy, rx, th = H * 0.835, W * 0.105, H * 0.036
        alc = (cx - W * 0.125, H * 0.12, W * 0.25, fl - H * 0.12)
        scr = {'l1': (0.170, 0.17, 0.185, 0.215), 'l2': (0.055, 0.11, 0.095, 0.30), 'l3': (0.205, 0.415, 0.150, 0.135),
               'l4': (0.075, 0.44, 0.105, 0.11), 'main': (0.655, 0.11, 0.275, 0.30), 'r2': (0.660, 0.44, 0.125, 0.105),
               'r3': (0.805, 0.44, 0.125, 0.105)}
        G = {'bench': (W * 0.175, W * 0.25, H * 0.115), 'desk': (W * 0.795, W * 0.2, H * 0.118), 'plant': (W * 0.955, H * 0.2),
             'lights': ((-0.02, 0.05), (0.12, 0.035), (0.26, 0.05), (0.375, 0.04), (0.625, 0.04), (0.76, 0.03), (0.9, 0.045), (1.02, 0.03))}
        vis = (W * 0.3, H * 0.9)
    else:
        fl, ph, cx = H * 0.71, H * 0.26, W * 0.5
        sy, rx, th = H * 0.79, W * 0.27, H * 0.022
        alc = (cx - W * 0.3, H * 0.31, W * 0.6, fl - H * 0.31)
        scr = {'main': (0.13, 0.09, 0.74, 0.18), 'l1': (0.03, 0.33, 0.145, 0.08), 'l2': (0.03, 0.425, 0.145, 0.115),
               'l4': (0.03, 0.555, 0.145, 0.055), 'l3': (0.825, 0.32, 0.145, 0.075), 'r2': (0.825, 0.41, 0.145, 0.08),
               'r3': (0.825, 0.505, 0.145, 0.07)}
        G = {'bench': (W * 0.1, W * 0.2, H * 0.036), 'desk': (W * 0.89, W * 0.18, H * 0.058), 'plant': (W * 0.1, H * 0.08),
             'lights': ((-0.03, 0.04), (0.2, 0.028), (0.5, 0.045), (0.8, 0.028), (1.03, 0.04))}
        vis = (W * 0.215, H * 0.9)
    G.update({'screens': {k: (x * W, y * H, w * W, h * H) for k, (x, y, w, h) in scr.items()}, 'rx': rx, 'ry': rx * 0.26, 'th': th,
              'lamp': (cx, alc[1] + ph * 0.07), 'ring': (cx, sy - ph * 0.62, ph * 0.5)})
    return {'floor': fl, 'person_h': ph, 'stand': (cx, sy), 'float': (cx, sy - ph * 0.3), 'visitor': vis,
            'screen': G['screens']['main'], 'alcove': alc, '_': G}


def _on(dial, wake):
    """0..1: how far a thing that wakes at `wake` is on at this dial (off or on when the dial rests, eased between)"""
    return C.smooth(C.clamp((C.clamp(dial) - wake) / STEP))


def screens(dial=1.0):
    """every screen in the order they wake: [(box, on 0..1)], the big one fifth"""
    S = layout()['_']['screens']
    return [(S[name], _on(dial, wake)) for name, _, _, wake in WAKE]


def framings():
    """camera keys: wide (the room), medium (the alcove, the stand and the screens beside it), close (the mascot), insert (the big screen; upright, the big screen with the mascot under it)"""
    A = layout()
    cx, sy = A['stand']
    ph = A['person_h']
    x, y, w, h = A['screen']
    if landscape():
        return {'wide': (1.0, C.W / 2, C.H / 2), 'medium': fit(1.3, cx, sy - ph * 0.62),
                'close': fit(C.H / (ph * 1.5), cx, sy - ph * 0.5),
                'insert': fit(min(C.W / (w * 1.14), C.H / (h * 1.3)), x + w / 2, y + h / 2)}
    top = A['alcove'][1] - C.H * 0.025                      # upright, the screen is as wide as the room: its framing takes the mascot in
    return {'wide': (1.0, C.W / 2, C.H / 2), 'medium': fit(1.4, cx, top + C.H / 2.8),
            'close': fit(2.1, cx, sy - ph * 0.52),
            'insert': fit(C.W / (w * 1.14), x + w / 2, 0)}


def _arch(ctx, x, top, w, bottom):
    """path: an opening with a round top, w wide, from `top` down to `bottom`"""
    r = w / 2
    ctx.new_sub_path(); ctx.move_to(x - r, bottom); ctx.line_to(x - r, top + r)
    ctx.arc(x, top + r, r, math.pi, 0); ctx.line_to(x + r, bottom); ctx.close_path()


def _ell(ctx, x, y, rx, ry, a0=0.0, a1=C.TAU):
    """path: an arc of an ellipse (a stroke after it keeps an even width)"""
    ctx.save(); ctx.translate(x, y); ctx.scale(rx, max(ry, 1e-3)); ctx.arc(0, 0, 1, a0, a1); ctx.restore()


def _picture(ctx, kind, x, y, w, h, t, col, seed):
    """what a lit screen shows, without a word: a voice, code, a chart, a memory map, a sweep, a calm presence"""
    s = look.S()
    r = C.rnd(seed)
    pale = C.alpha(s.paper, 0.8)
    u = min(w, h)
    if kind == 'wave':                                         # a voice: bars rising and falling about the middle
        n = 21
        for i in range(n):
            f = (i + 0.5) / n
            a = (0.2 + 0.8 * abs(math.sin(t * 1.1 + i * 0.55) * math.cos(t * 0.37 + i * 0.21))) * math.sin(f * math.pi) ** 1.3
            bh = h * (0.06 + 0.62 * a)
            C.rect(ctx, x + w * (0.07 + 0.86 * f) - w * 0.013, y + h / 2 - bh / 2, w * 0.026, bh, C.mixc(col, s.paper, 0.25 * a), w * 0.013)
    elif kind == 'code':                                       # lines of code as bars, scrolling up, a cursor at the end
        lh = h / 9
        sc = t * 0.22
        for i in range(11):
            row = i + int(sc)
            rr = C.rnd(seed * 100 + row)
            yy = y + (i - sc % 1) * lh + lh * 0.3
            xx = x + w * (0.1 + 0.08 * rr.choice((0, 1, 1, 2)))
            for k in range(rr.randint(1, 3)):
                tw = w * rr.uniform(0.12, 0.3)
                if xx + tw > x + w * 0.92:
                    break
                C.rect(ctx, xx, yy, tw, lh * 0.34, C.alpha((col, pale, s.secondary)[rr.randrange(3)], 0.9), lh * 0.17)
                xx += tw + w * 0.05
        if (t * 1.3) % 1 < 0.55:
            C.rect(ctx, x + w * 0.62, y + h * 0.82, w * 0.05, lh * 0.5, pale)
    elif kind == 'bars':                                       # a chart of bars that breathe
        n = 6
        for i in range(n):
            v = 0.3 + 0.55 * r.random() + 0.12 * math.sin(t * 0.8 + i * 1.7)
            C.rect(ctx, x + w * (0.1 + 0.8 * i / n), y + h * (0.88 - 0.72 * v), w * 0.8 / n * 0.62, h * 0.72 * v,
                   C.alpha(col if i % 2 else pale, 0.9), u * 0.03)
        C.rect(ctx, x + w * 0.08, y + h * 0.88, w * 0.84, h * 0.025, C.alpha(s.paper, 0.5))
    elif kind == 'line':                                       # a line that keeps drawing itself to the left
        pts = [(x + w * (0.06 + 0.88 * i / 24), y + h * (0.55 - 0.26 * C.noise1(i * 0.28 + t * 0.35, seed))) for i in range(25)]
        ctx.new_path(); ctx.move_to(pts[0][0], y + h)
        for p in pts:
            ctx.line_to(*p)
        ctx.line_to(pts[-1][0], y + h); ctx.close_path(); C.fill(ctx, C.alpha(col, 0.28))
        C.line(ctx, pts, C.mixc(col, s.paper, 0.3), u * 0.035)
        C.circle(ctx, *pts[-1], u * 0.05, pale)
    elif kind == 'dots':                                       # a memory map: cells that come and go
        nx, ny = (5, 4) if w >= h else (4, 5)
        for j in range(ny):
            for i in range(nx):
                v = 0.5 + 0.5 * math.sin(t * r.uniform(0.3, 1.1) + r.uniform(0, 6))
                c = col if r.random() < 0.6 else pale
                cw, ch = w * 0.8 / nx, h * 0.76 / ny
                C.rect(ctx, x + w * 0.1 + i * cw + cw * 0.14, y + h * 0.12 + j * ch + ch * 0.14, cw * 0.72, ch * 0.72, C.alpha(c, 0.25 + 0.7 * v), u * 0.03)
    elif kind == 'radar':                                      # a sweep turning over rings
        cx, cy, rr = x + w / 2, y + h / 2, u * 0.4
        for k in (1.0, 0.62, 0.28):
            ctx.new_path(); ctx.arc(cx, cy, rr * k, 0, C.TAU); C.stroke(ctx, C.alpha(col, 0.55), u * 0.018)
        a = t * 0.7
        for k in range(10):
            C.line(ctx, [(cx, cy), (cx + math.cos(a - k * 0.09) * rr, cy + math.sin(a - k * 0.09) * rr)], C.alpha(col, 0.5 * (1 - k / 10)), u * 0.03)
        for k in range(3):
            pa, pr = r.uniform(0, C.TAU), rr * r.uniform(0.3, 0.9)
            C.circle(ctx, cx + math.cos(pa) * pr, cy + math.sin(pa) * pr, u * 0.03, C.alpha(pale, 0.4 + 0.6 * C.clamp(1 - ((a - pa) % C.TAU) / 2.5)))
    else:                                                      # 'orb': a calm presence, rings breathing round a point
        cx, cy = x + w / 2, y + h / 2
        b = 0.5 + 0.5 * math.sin(t * 0.9)
        for k in range(4):
            ctx.new_path(); ctx.arc(cx, cy, u * (0.1 + 0.085 * k + 0.012 * b * k), 0, C.TAU)
            C.stroke(ctx, C.alpha(C.mixc(col, s.paper, 0.15), 0.5 - 0.11 * k), u * 0.012)
        C.circle(ctx, cx, cy, u * (0.04 + 0.01 * b), C.alpha(C.mixc(col, s.paper, 0.4), 0.8))


def _string(G, k):
    """the points of the string of lights between pin k and pin k + 1: a sagging curve, 13 points"""
    (x0, y0), (x1, y1) = G['lights'][k], G['lights'][k + 1]
    sag = abs(x1 - x0) * C.W * 0.11
    return [(C.mix(x0, x1, f) * C.W, C.mix(y0, y1, f) * C.H + sag * 4 * f * (1 - f)) for f in (i / 12 for i in range(13))]


def back(ctx, t, dial=0.0, **o):
    """the wall with its screens and alcove, the floor, the shelf and the desk, the stand, then the night and the lights that open it"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    fl, ph = A['floor'], A['person_h']
    cx, sy = A['stand']
    rx, ry, th = G['rx'], G['ry'], G['th']
    ax, ay, aw, ah = A['alcove']
    wide = landscape()
    night = C.shade(tone('night'), -0.55)
    wall = C.mixc(tone('wall'), tone('night'), 0.6)
    floor = C.mixc(tone('floor'), tone('night'), 0.45)
    dark = C.mixc(s.ink, s.muted, 0.2)
    lit = [(name, kind, tone(col), _on(d, wake)) for name, kind, col, wake in WAKE]
    area = sum(G['screens'][n][2] * G['screens'][n][3] for n, *_ in lit)
    awake = sum(G['screens'][n][2] * G['screens'][n][3] * on for n, _, _, on in lit) / area        # how much of the glass is lit
    spot = C.clamp(o.get('spot', C.smooth(C.clamp((d - 0.3) / 0.45))))
    halo = _on(d, 0.72)
    # ---- the room in its own colours
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, wall)
        ctx.set_source(C.lgrad(0, 0, 0, fl, [(0, C.alpha(night, 0.3)), (1, C.alpha(night, 0.0))]))
        ctx.rectangle(-300, -300, W + 600, fl + 300); ctx.fill()
        pw = ph * 0.62                                          # wall panels
        for k in range(-3, int(W / pw) + 4):
            C.rect(ctx, cx + (k + 0.5) * pw - 2, -300, 4, fl + 300, C.alpha(s.ink, 0.07))
    for x, y, w, h in G['screens'].values():                   # each screen's cable runs down the wall to the skirting
        C.line(ctx, [(x + w * 0.5, y + h), (x + w * 0.5, fl - ph * 0.03)], C.alpha(s.ink, 0.3), ph * 0.01)
    # the alcove: a recess with a round top, its reveal on the left and over the top, lighter toward the floor
    with C.bleed():
        ctx.new_path(); _arch(ctx, cx, ay - ph * 0.03, aw + ph * 0.06, fl); C.fill(ctx, C.mixc(wall, s.paper, 0.14))
        ctx.new_path(); _arch(ctx, cx, ay, aw, fl); C.fill(ctx, C.mixc(wall, s.ink, 0.5))
        with C.clip(ctx, lambda: _arch(ctx, cx, ay, aw, fl)):
            ctx.new_path(); _arch(ctx, cx + ph * 0.045, ay + ph * 0.045, aw, fl + 10); C.fill(ctx, C.mixc(wall, night, 0.42))
            ctx.set_source(C.lgrad(0, ay, 0, fl, [(0, C.alpha(night, 0.45)), (0.7, C.alpha(night, 0.0))]))
            ctx.rectangle(ax, ay, aw, ah); ctx.fill()
    hx, hy, hr = G['ring']
    ctx.new_path(); ctx.arc(hx, hy, hr, 0, C.TAU); C.stroke(ctx, C.mixc(wall, s.ink, 0.55), ph * 0.04)      # the ring, unlit
    lx, ly = G['lamp']
    C.rect(ctx, lx - ph * 0.012, ay, ph * 0.024, ly - ay, dark)
    look.block(ctx, lambda: C.poly(ctx, [(lx - ph * 0.05, ly - ph * 0.02), (lx + ph * 0.05, ly - ph * 0.02), (lx + ph * 0.085, ly + ph * 0.05), (lx - ph * 0.085, ly + ph * 0.05)]), dark, shadow=False)
    # the floor: boards running to the wall, a skirting board
    with C.bleed():
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, floor)
        ctx.set_source(C.lgrad(0, fl, 0, H, [(0, C.alpha(s.ink, 0.16)), (1, C.alpha(s.ink, 0.0))]))
        ctx.rectangle(-300, fl, W + 600, H - fl + 300); ctx.fill()
        for k in range(-14, 15):
            C.line(ctx, [(cx + k * ph * 0.42, fl), (cx + k * ph * 0.42 * 1.9, H + 60)], C.alpha(s.ink, 0.1), 3)
        C.rect(ctx, -300, fl - ph * 0.035, W + 600, ph * 0.035, C.mixc(wall, s.ink, 0.3))
        C.rect(ctx, ax, fl - ph * 0.035, aw, ph * 0.04, C.mixc(wall, night, 0.55))
    # a round rug under the stand
    with C.bleed():
        ctx.new_path(); C.oval(ctx, cx, sy + th * 1.1, rx * (1.85 if wide else 1.72), ry * 2.1); C.fill(ctx, C.mixc(s.soft, floor, 0.35))
        ctx.new_path(); _ell(ctx, cx, sy + th * 1.1, rx * (1.68 if wide else 1.56), ry * 1.88); C.stroke(ctx, C.alpha(s.paper, 0.35), ph * 0.014)
    # the screens on the wall, dark for now: a bracket, a frame, the glass, a cable down to the skirting
    for name, kind, col, on in lit:
        x, y, w, h = G['screens'][name]
        b = max(min(w, h) * 0.036, ph * 0.014)
        look.block(ctx, lambda x=x, y=y, w=w, h=h, b=b: C.rrect(ctx, x - b, y - b, w + 2 * b, h + 2 * b, b * 1.2), dark, shadow=False)
        C.rect(ctx, x, y, w, h, C.mixc(tone('screen'), s.ink, 0.35), b * 0.4)
        ctx.new_path(); C.poly(ctx, [(x + w * 0.62, y), (x + w * 0.8, y), (x + w * 0.5, y + h), (x + w * 0.32, y + h)]); C.fill(ctx, C.alpha(s.paper, 0.035))
    # the string of lights, its bulbs out
    bulbs = []
    for k in range(len(G['lights']) - 1):
        if wide and k == 3:                                    # it is pinned either side of the alcove, not across it
            continue
        pts = _string(G, k)
        C.line(ctx, pts, C.alpha(s.ink, 0.55), ph * 0.008)
        bulbs += pts[1:-1:2] if wide else pts[1:-1]
    for i, (bx, by) in enumerate(bulbs):
        C.circle(ctx, bx, by + ph * 0.018, ph * 0.014, C.mixc(wall, s.ink, 0.4))
    # the shelf and the desk against the wall, things standing on their tops
    base = fl + ph * 0.03
    bx, bw, bh = G['bench']
    if wide:
        C.soft_shadow(ctx, bx, base, bw * 0.55, ph * 0.04, 0.25)
        look.block(ctx, lambda: C.rrect(ctx, bx - bw / 2, base - bh, bw, bh * 0.9, ph * 0.012), tone('wood'), shadow=False)
        for q in range(3):                                     # three doors and their pulls
            C.rect(ctx, bx - bw / 2 + bw * (q / 3) + bw * 0.012, base - bh * 0.88, bw / 3 - bw * 0.024, bh * 0.7, C.alpha(s.ink, 0.1), ph * 0.008)
            C.rect(ctx, bx - bw / 2 + bw * (q / 3 + 1 / 6) - bw * 0.03, base - bh * 0.8, bw * 0.06, bh * 0.045, C.alpha(s.paper, 0.4), bh * 0.02)
        for q in (-0.42, 0.42):
            C.rect(ctx, bx + q * bw - ph * 0.012, base - bh * 0.1, ph * 0.024, bh * 0.1, C.mixc(tone('wood'), s.ink, 0.4))
        top = base - bh
        props.plant(ctx, bx - bw * 0.36, top, ph * 0.2, 'snake', pot='soft', t=t, shadow=False)
        for q, (c, ww) in enumerate((('primary', 0.2), ('paper', 0.17), ('accent', 0.19))):      # three books lying in a stack
            C.rect(ctx, bx + bw * 0.02 - ph * ww / 2 + q * ph * 0.01, top - ph * 0.035 * (q + 1), ph * ww, ph * 0.035, C.mixc(tone(c), s.ink, 0.12), ph * 0.006)
        Wd.mug(ctx, bx + bw * 0.33, top, ph * 0.075, fill='accent', t=t)
    else:
        props.plant(ctx, G['plant'][0], base, G['plant'][1], 'leafy', pot='accent', t=t)
    dx, dw, dh = G['desk']
    D = props.desk(ctx, dx, base, dw, dh, panel=wide)
    L = props.laptop(ctx, dx - dw * 0.1, D['top'], dw * (0.34 if wide else 0.5), on=0.0, t=t)
    if wide:
        Wd.mug(ctx, dx + dw * 0.3, D['top'], ph * 0.075, fill='soft', t=t)
        props.plant(ctx, G['plant'][0], base, G['plant'][1], 'leafy', pot='accent', t=t)
    # cables from the stand across the floor to the wall
    with C.bleed():
        for sg, ex in ((-1, bx + bw * 0.3), (1, dx - dw * 0.45)) if wide else ((-1, cx - aw * 0.6), (1, cx + aw * 0.6)):
            ctx.new_path(); ctx.move_to(cx + sg * rx * 0.86, sy + th * 0.8)
            ctx.curve_to(cx + sg * rx * 1.5, sy + th * 1.6, ex - sg * ph * 0.2, fl + ph * 0.22, ex, fl + ph * 0.02)
            C.stroke(ctx, C.mixc(s.ink, floor, 0.25), ph * 0.016)
    # the stand: a low drum, its top a little lighter, a groove for the ring of lights round its side
    C.soft_shadow(ctx, cx, sy + th, rx * 1.25, ry * 1.5, 0.3)
    body = C.mixc(dark, tone('metal'), 0.22)

    def drum():
        """path: the stand, a low drum seen from a little above"""
        ctx.new_sub_path(); _ell(ctx, cx, sy + th, rx, ry, 0, math.pi); ctx.line_to(cx - rx, sy)
        _ell(ctx, cx, sy, rx, ry, math.pi, C.TAU); ctx.close_path()
    look.block(ctx, drum, body, shadow=False)
    with C.clip(ctx, drum):
        ctx.set_source(C.lgrad(cx - rx, 0, cx + rx, 0, [(0, C.alpha(s.ink, 0.35)), (0.4, C.alpha(s.ink, 0.0)), (0.62, C.alpha(s.paper, 0.06)), (1, C.alpha(s.ink, 0.4))]))
        ctx.paint()
    ctx.new_path(); C.oval(ctx, cx, sy, rx, ry); C.fill(ctx, C.mixc(body, s.paper, 0.16))
    ctx.new_path(); _ell(ctx, cx, sy, rx * 0.8, ry * 0.8); C.stroke(ctx, C.alpha(s.ink, 0.22), ph * 0.012)
    ctx.new_path(); C.oval(ctx, cx, sy, rx * 0.34, ry * 0.34); C.fill(ctx, C.alpha(s.ink, 0.16))
    # ---- the night over all of it, thinner as the screens come on
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(night, C.mix(0.76, 0.1, C.smooth(awake) ** 1.4)))
    # ---- and the lights that open it: each lit screen, its picture, its glow on the wall and on the floor
    gcol = tone('glow')
    for i, (name, kind, col, on) in enumerate(lit):
        if on <= 0.004:
            continue
        x, y, w, h = G['screens'][name]
        br = 0.93 + 0.07 * C.wob(t, 0.21, i * 1.7)
        glow(ctx, x + w / 2, y + h / 2, max(w, h) * 1.15, col, 0.26 * on * br)
        with C.bleed():
            ctx.save(); ctx.translate(x + w / 2, fl + (H - fl) * 0.3); ctx.scale(1, 0.22)
            glow(ctx, 0, 0, max(w, h) * 1.3, col, 0.2 * on * br)
            ctx.restore()

        def glass(x=x, y=y, w=w, h=h, kind=kind, col=col, i=i, name=name):
            """one lit screen: its glass, its light, its picture"""
            C.rect(ctx, x, y, w, h, C.mixc(C.mixc(tone('screen'), s.ink, 0.2), col, 0.2), min(w, h) * 0.02)
            ctx.set_source(C.lgrad(x, y, x, y + h, [(0, C.alpha(col, 0.16)), (1, C.alpha(col, 0.0))])); ctx.rectangle(x, y, w, h); ctx.fill()
            if not (o.get('blank') or (name == 'main' and o.get('blank_screen'))):
                with C.clip(ctx, lambda: ctx.rectangle(x, y, w, h)):
                    _picture(ctx, kind, x, y, w, h, t, col, 31 + i)
        C.group(ctx, glass, on)
        k = math.sin(on * math.pi)                             # waking: a bright line opens across the glass
        if k > 0.02:
            C.rect(ctx, x + w * 0.5 * (1 - on), y + h / 2 - h * 0.012, w * on, h * 0.024, C.alpha(s.paper, 0.9 * k))
    lon = _on(d, 0.2)                                           # the laptop on the desk
    if lon > 0.004:
        x, y, w, h = L['screen']
        C.rect(ctx, x, y, w, h, C.alpha(C.mixc(tone('screen'), gcol, 0.5), lon), w * 0.01)
        for q in range(3):
            C.rect(ctx, x + w * 0.12, y + h * (0.2 + 0.22 * q), w * (0.5, 0.7, 0.35)[q], h * 0.1, C.alpha(s.paper, 0.6 * lon), h * 0.05)
        glow(ctx, x + w / 2, y + h / 2, w * 1.1, gcol, 0.22 * lon)
    if halo > 0.004:                                            # the ring on the alcove's wall, behind whoever stands there
        k = halo * (0.9 + 0.1 * C.wob(t, 0.16))
        glow(ctx, hx, hy, hr * 1.9, gcol, 0.3 * k)
        ctx.new_path(); ctx.arc(hx, hy, hr, 0, C.TAU); C.stroke(ctx, C.alpha(gcol, 0.25 * k), ph * 0.085)
        ctx.new_path(); ctx.arc(hx, hy, hr, 0, C.TAU); C.stroke(ctx, C.alpha(C.mixc(gcol, s.paper, 0.55), k), ph * 0.028)
    cols = (s.accent, s.paper, gcol, s.soft)                    # the string of lights comes on bulb by bulb, and twinkles
    for i, (bx_, by_) in enumerate(bulbs):
        k = _on(d, 0.78 + 0.13 * i / max(len(bulbs) - 1, 1)) * (0.8 + 0.2 * math.sin(t * 1.7 + i * 2.4))
        if k > 0.004:
            glow(ctx, bx_, by_ + ph * 0.018, ph * 0.09, cols[i % 4], 0.5 * k)
            C.circle(ctx, bx_, by_ + ph * 0.018, ph * 0.014, C.alpha(C.mixc(cols[i % 4], s.paper, 0.4), k))
    if spot > 0.004:                                            # the spot: a cone from the lamp down to the stand
        _cone(ctx, A, 0.3 * spot)
        with C.bleed():
            ctx.save(); ctx.translate(cx, sy); ctx.scale(1, ry / rx)
            glow(ctx, 0, 0, rx * 1.25, s.paper, 0.4 * spot)
            ctx.restore()
        C.circle(ctx, lx, ly + ph * 0.05, ph * 0.05, C.alpha(s.paper, 0.85 * spot))
    # the ring of lights round the stand: the one in front is the standby light, the rest follow the dial round
    n = 25
    reach = C.smooth(C.clamp(d / 0.9))
    breath = 0.5 + 0.5 * math.sin(t * C.TAU / 4.0 + 0.6)
    for i in range(n):
        a = math.pi * (0.07 + 0.86 * i / (n - 1))
        far = abs(i - n // 2) / (n // 2)
        k = 1.0 if far == 0 else C.smooth(C.clamp((reach - far * 0.92) / 0.08))
        px, py = cx + rx * math.cos(a), sy + th * 0.52 + ry * math.sin(a)
        seg = lambda a=a: _ell(ctx, cx, sy + th * 0.52, rx, ry, a - 0.035, a + 0.035)
        ctx.new_path(); seg(); C.stroke(ctx, C.mixc(body, s.ink, 0.4), th * 0.24, cap_round=False)
        if k > 0.004:
            b = k * (C.mix(0.35 + 0.65 * breath, 1.0, reach) if far == 0 else 0.92 + 0.08 * math.sin(t * 1.3 + i))
            ctx.new_path(); seg(); C.stroke(ctx, C.alpha(C.mixc(gcol, s.paper, 0.35), b), th * 0.24, cap_round=False)
            if far == 0 or i % 3 == 0:
                glow(ctx, px, py, ph * (0.42 if far == 0 else 0.2), gcol, (0.7 if far == 0 else 0.22) * b)
    if reach < 0.999:                                           # asleep, the standby light is all there is: it reaches the floor and the alcove
        k = (0.35 + 0.65 * breath) * (1 - reach)
        with C.bleed():
            ctx.save(); ctx.translate(cx, sy + th + ry * 1.25); ctx.scale(1, 0.3)
            glow(ctx, 0, 0, rx * 2.0, gcol, 0.5 * k)
            ctx.restore()
        with C.clip(ctx, lambda: _arch(ctx, cx, ay, aw, fl)):
            glow(ctx, cx, fl, aw * 0.75, gcol, 0.22 * k)


def _cone(ctx, A, a):
    """the spot's light from the lamp down to the stand's top, strength a"""
    s = look.S()
    G = A['_']
    cx, sy = A['stand']
    lx, ly = G['lamp']
    ph = A['person_h']
    ctx.new_path()
    ctx.move_to(lx - ph * 0.05, ly + ph * 0.05); ctx.line_to(lx + ph * 0.05, ly + ph * 0.05)
    _ell(ctx, cx, sy, G['rx'] * 0.92, G['ry'] * 0.92, 0, math.pi); ctx.close_path()
    ctx.set_source(C.lgrad(0, ly, 0, sy + G['ry'], [(0, C.alpha(s.paper, a)), (0.55, C.alpha(s.paper, a * 0.45)), (1, C.alpha(s.paper, a * 0.2))]))
    ctx.fill()


def front(ctx, t, dial=0.0, **o):
    """the spot's light and its dust over whoever stands in it, and near the camera a cushion and the leaves of a plant"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    cx, sy = A['stand']
    ph = A['person_h']
    lx, ly = G['lamp']
    spot = C.clamp(o.get('spot', C.smooth(C.clamp((d - 0.3) / 0.45))))
    if spot > 0.004:
        _cone(ctx, A, 0.1 * spot)
        r = C.rnd(5)
        span = sy - ly - ph * 0.15
        for i in range(18):                                    # dust drifting up through the light
            f = (r.random() + t * r.uniform(0.012, 0.03)) % 1.0
            yy = sy - ph * 0.05 - f * span
            wd = C.mix(G['rx'] * 0.85, ph * 0.08, f)
            xx = cx + wd * (r.uniform(-1, 1) + 0.12 * math.sin(t * r.uniform(0.2, 0.5) + i))
            C.circle(ctx, xx, yy, ph * r.uniform(0.004, 0.009), C.alpha(s.paper, 0.5 * spot * math.sin(f * math.pi)))
    # near the camera, darker than the room: a floor cushion, and leaves coming in from the other corner
    awake = sum(b[2] * b[3] * on for b, on in screens(d)) / sum(b[2] * b[3] for b, _ in screens(d))
    night = C.shade(tone('night'), -0.55)
    dim = C.mix(0.88, 0.55, C.smooth(awake))
    rim = tone('glow')
    with C.bleed():
        ux, uy, ur = (W * 0.9, H * 0.93, ph * 0.5) if landscape() else (W * 0.9, H * 0.955, ph * 0.42)
        cush = C.mixc(C.mixc(tone('primary'), s.soft, 0.35), night, dim)

        def side():
            """path: the side of a round floor cushion (its top is laid over it)"""
            ctx.new_sub_path(); ctx.move_to(ux - ur, uy)
            ctx.curve_to(ux - ur * 1.12, uy + ur * 0.5, ux - ur * 1.05, H + 80, ux - ur * 0.9, H + 80)
            ctx.line_to(ux + ur * 0.9, H + 80); ctx.curve_to(ux + ur * 1.05, H + 80, ux + ur * 1.12, uy + ur * 0.5, ux + ur, uy)
            ctx.close_path()
        look.block(ctx, side, C.mixc(cush, s.ink, 0.22), shadow=False)
        with C.clip(ctx, side):
            for q in (-0.55, 0.0, 0.55):
                ctx.new_path(); ctx.move_to(ux + q * ur, uy + ur * 0.25); ctx.curve_to(ux + q * ur * 1.12, uy + ur * 0.6, ux + q * ur * 1.14, H, ux + q * ur * 1.1, H + 80)
                C.stroke(ctx, C.alpha(s.ink, 0.16), ph * 0.01)
        look.block(ctx, lambda: C.oval(ctx, ux, uy, ur, ur * 0.3), cush, shadow=False)
        ctx.new_path(); _ell(ctx, ux, uy, ur * 0.93, ur * 0.26); C.stroke(ctx, C.alpha(s.ink, 0.14), ph * 0.01)
        ctx.new_path(); _ell(ctx, ux, uy, ur, ur * 0.3, math.pi * 1.05, math.pi * 1.6); C.stroke(ctx, C.alpha(rim, 0.4 * C.smooth(awake)), ph * 0.016)
        C.circle(ctx, ux, uy, ur * 0.06, C.alpha(s.ink, 0.2))
        px, py = (W * -0.01, H * 1.03) if landscape() else (W * -0.02, H * 1.01)
        leaf = C.mixc(C.mixc(tone('plant'), s.ink, 0.25), night, dim)
        for i, (ang, ln) in enumerate(((-1.25, 0.62), (-0.95, 0.8), (-0.62, 0.7), (-0.3, 0.52), (-1.5, 0.45))):
            a = ang + 0.03 * math.sin(t * 0.6 + i * 1.3)
            L = ph * ln * (1.0 if landscape() else 0.8)
            tx_, ty_ = px + math.cos(a) * L, py + math.sin(a) * L
            nx, ny = -math.sin(a) * L * 0.16, math.cos(a) * L * 0.16
            mx, my = px + math.cos(a) * L * 0.5, py + math.sin(a) * L * 0.5

            def blade(tx_=tx_, ty_=ty_, nx=nx, ny=ny, mx=mx, my=my):
                """path: one leaf of the plant in front"""
                ctx.new_sub_path(); ctx.move_to(px, py)
                ctx.curve_to(mx + nx * 1.4, my + ny * 1.4, tx_ + nx * 0.5, ty_ + ny * 0.5, tx_, ty_)
                ctx.curve_to(tx_ - nx * 0.5, ty_ - ny * 0.5, mx - nx * 1.4, my - ny * 1.4, px, py); ctx.close_path()
            look.block(ctx, blade, C.mixc(leaf, s.ink, 0.1 * (i % 2)), shadow=False)
            C.line(ctx, [(px, py), (tx_, ty_)], C.alpha(s.ink, 0.2), ph * 0.008)
