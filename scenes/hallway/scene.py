"""Hallway: the front hall of a home from inside, straight on to the front door: a glazed side light beside it, keys
on a hook, a coat rack, a bench with shoes under it, a console with a mirror and a vase, an umbrella stand, a runner
from the door to the camera and a lamp hanging over it.

The film stands people on `hall` (feet: in the hall, by the bench) and `door` (feet: in the doorway, as someone comes
in), seats one on `bench` (`sit('bench', build)` gives the point and height for figure.person(..., 'sit-chair'),
facing the camera, to tie a shoe), and hangs things where `hook_l`, `hook_r` and `keys` say. dial 0: a Saturday morning, a
suitcase packed by the door, everyone's coat on the rack, keys on the hook, shoes under the bench, tulips fresh. Then
they leave for a week (the keys, the coats, the shoes, the umbrella and the suitcase go), the days and nights pass in
the side light, the post drops through the letterbox and piles up on the mat, the tulips wilt and drop their petals;
dial 1: an evening a week later, the porch light on, the door opening and the suitcase back in the doorway.
Options: door (0..1, the door's swing, overriding the dial's), post (0..1, how much post, overriding the dial's),
lamp (0..1, the hall lamp). Anchors: hall, door (feet), bench (seat top), keys (the hook), hook_l and hook_r (the
coat rack's two front hooks), mat (the middle of the doormat), mirror (box), floor, person_h.
"""
import math
from motionkit import core as C, look, amb, props
from motionkit.scenes import tone, fit, landscape, glow, come, pieces, arrive

SEAT_H = 0.2214                                         # the bench's seat top above the floor, in person heights (pop-sam's)
STANDINS = {'hall': 'stand', 'bench': ('seated', 1.0)}
SHEET = {'close': {'door': 0.0}}


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    land = landscape()
    ph = H * (0.46 if land else 0.3)
    fl = H * (0.74 if land else 0.63)                     # the foot of the back wall
    dh = ph * 1.2                                         # the door's height
    if land:
        door, side, keys, rack, bench, cons, umb = (W * 0.4, W * 0.495, W * 0.565, W * 0.665, W * 0.84, W * 0.13, W * 0.265)
    else:
        door, side, keys, rack, bench, cons, umb = (W * 0.28, W * 0.47, W * 0.56, W * 0.87, W * 0.68, None, W * 0.075)
    bfoot = fl + ph * 0.07                                # the bench's feet, a little out from the wall
    A = {'floor': fl, 'person_h': ph}
    A['door'] = (door, fl + ph * 0.02)
    A['hall'] = ((door + rack) / 2 if land else W * 0.42, fl + ph * (0.32 if land else 0.45))
    A['bench'] = (bench, bfoot - ph * SEAT_H)
    A['keys'] = (keys, fl - ph * 0.92)
    rh = ph * (1.05 if land else 0.92)
    A['hook_l'] = (rack - rh * 0.13, fl - rh * 0.895)
    A['hook_r'] = (rack + rh * 0.13, fl - rh * 0.895)
    A['mat'] = (door, fl + ph * 0.1)
    mw = ph * (0.42 if land else 0.34)
    mx = cons if land else W * 0.7
    A['mirror'] = (mx - mw / 2, fl - ph * (1.32 if land else 1.2), mw, ph * (0.52 if land else 0.46))
    A['_'] = {'door': door, 'dh': dh, 'side': side, 'rack': rack, 'rh': rh, 'bfoot': bfoot, 'cons': cons, 'umb': umb}
    return A


def sit(name='bench', build='pop-sam', pose='sit-chair'):
    """(x, y, h) for a person seated on the bench: figure.person(ctx, x, y, h, build, pose, yaw=90) rests the hips on
    its seat, facing the camera (turn the yaw toward 60 or 120 to look at the door or away)"""
    from motionkit import figure as F
    A = layout()
    x, top = A[name]
    h = A['person_h'] * F.height_of(build) / F.height_of('pop-sam')
    return x, top - F.seat_y(build, 0.0, h, pose), h


def framings():
    """camera keys: wide (the hall), medium (the door, the keys and the rack), close (the door), bench"""
    A = layout()
    ph, fl = A['person_h'], A['floor']
    G = A['_']
    land = landscape()
    bx, by = A['bench']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.4 if land else 1.3, (G['door'] + G['rack']) / 2 if land else C.W / 2, fl - ph * 0.5),
            'close': fit(1.8 if land else 1.7, G['door'], fl - ph * 0.56),
            'bench': fit(2.0 if land else 1.7, bx, by - ph * 0.2)}


def _story(d, o):
    """the week, as numbers: here (1 before they leave), day (the light outside 0..1), post (how much has come),
    wilt, porch (the porch light), door, back (the suitcase home again)"""
    here = 1.0 - C.clamp((d - 0.05) / 0.2)
    u = C.clamp((d - 0.26) / 0.6)                         # three days and nights
    day = 0.5 + 0.5 * math.cos(u * 3 * C.TAU) if 0 < u < 1 else 1.0
    day = day * (1 - C.smooth(C.clamp((d - 0.86) / 0.08))) + 0.0
    post = C.clamp((d - 0.28) / 0.58)
    wilt = C.smooth(C.clamp((d - 0.3) / 0.55))
    porch = C.smooth(C.clamp((d - 0.88) / 0.05))
    door = C.smooth(C.clamp((d - 0.92) / 0.07))
    back = come(d, 0.965, 0.06)
    return dict(here=here, day=day, post=C.clamp(o.get('post', post)), wilt=wilt, porch=porch,
                door=C.clamp(o.get('door', door)), back=back)


def _gone(here, i, n):
    """1 while thing i of n is still here, 0 once it has gone (they leave one after the other, each over a moment)"""
    return C.smooth(C.clamp((here - i * 0.7 / (n - 1)) / 0.3))


def back(ctx, t, dial=0.0, **o):
    """the wall and the floor, the door with what is outside, the side light, the keys, the coat rack, the console,
    the mirror and the vase, the bench and the shoes, the umbrella stand, the runner, the mat and the post on it"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    S = _story(d, o)
    ph, fl = A['person_h'], A['floor']
    night = 1 - S['day']
    wall = C.mixc(C.mixc(tone('wall'), s.accent, 0.1), C.mixc(tone('night'), s.primary, 0.2), 0.22 * night)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, wall)
        C.rect(ctx, -300, fl - ph * 0.5, W + 600, ph * 0.5, C.mixc(wall, s.paper, 0.35))             # panelling below
        for i in range(-2, 30):                                                                   # its panels
            x = i * ph * 0.42
            C.rect(ctx, x + ph * 0.05, fl - ph * 0.44, ph * 0.32, ph * 0.36, C.alpha(s.ink, 0.04), ph * 0.01)
        C.rect(ctx, -300, fl - ph * 0.52, W + 600, ph * 0.025, C.mixc(wall, s.paper, 0.6))           # the rail on it
        C.rect(ctx, -300, -300, W + 600, 300 + ph * 0.05, C.mixc(wall, s.paper, 0.3))               # the cornice
        floor = C.mixc(tone('wood'), s.paper, 0.25)
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, floor)
        vx = G['door']
        for k in range(-24, 25):                                                                  # boards to the door
            C.line(ctx, [(vx + k * ph * 0.16, fl), (vx + k * ph * 0.16 * (1 + (H - fl) / ph * (1.6 if landscape() else 1.0)), H + 40)], C.alpha(s.ink, 0.07), 2)
        C.rect(ctx, -300, fl - ph * 0.04, W + 600, ph * 0.04, C.mixc(tone('wood'), s.ink, 0.25))     # the skirting
    _door(ctx, A, s, t, S)
    _sidelight(ctx, A, s, t, S)
    _runner(ctx, A, s, t, S)
    _keys(ctx, A, s, t, S)
    worn = (('hat', 'accent', _gone(S['here'], 1, 6)), ('scarf', 'secondary', _gone(S['here'], 2, 6)), ('coat', 'primary', _gone(S['here'], 3, 6)))

    def rack(least):
        """the rack with every garment that is at least this much here"""
        props.coat_rack(ctx, G['rack'], fl + ph * 0.03, G['rh'], t=t, **{n: (c if k >= least else None) for n, c, k in worn})
    rack(0.996)
    for k in sorted({k for _, _, k in worn if 0.004 < k < 0.996}, reverse=True):       # one being taken off its hook
        C.group(ctx, lambda: rack(k), k)
    if G['cons'] is not None:
        _console(ctx, A, s, t, S)
    _umbrellas(ctx, A, s, t, S)
    _bench(ctx, A, s, t, S)
    if landscape():
        props.picture(ctx, A['bench'][0], fl - ph * 1.2, ph * 0.5, ph * 0.36, 'hills')
    else:
        _mirror(ctx, A, s, t, S)
        props.picture(ctx, C.W * 0.64, fl - ph * 1.72, ph * 0.42, ph * 0.3, 'hills')
        props.wall_clock(ctx, C.W * 0.88, fl - ph * 1.68, ph * 0.09, 8.2 + 2 * C.smooth(d), t)
    _post(ctx, A, s, t, S)
    _suitcase(ctx, A, s, t, S)
    lamp = C.clamp(o.get('lamp', C.smooth(C.clamp((night - 0.35) * 3)) * (1 - S['here']) * 0.0 + S['porch']))
    px = (G['door'] + G['side']) / 2 + ph * 0.45 if landscape() else C.W * 0.45
    props.pendant(ctx, px, -10, fl - ph * (1.46 if landscape() else 1.75) + 10, ph * 0.16, lit=lamp, t=t)
    with C.bleed():                                                                               # the night in the hall
        C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(C.mixc(tone('night'), s.primary, 0.3), 0.22 * night * (1 - 0.6 * lamp)))


def _outside(ctx, box, s, t, S):
    """what the open door shows: the porch, the path, a hedge and the sky of the hour"""
    x, y, w, h = box
    night = 1 - S['day']
    sky = C.mixc(C.mixc(tone('sky'), s.paper, 0.2), C.mixc(tone('night'), s.primary, 0.25), night)
    ctx.set_source(C.lgrad(0, y, 0, y + h, [(0, C.mixc(sky, s.primary, 0.15)), (1, C.mixc(sky, s.accent, 0.2 * night))])); ctx.paint()
    C.rect(ctx, x - 10, y + h * 0.62, w + 20, h * 0.2, C.mixc(C.mixc(tone('plant'), s.ink, 0.35), tone('night'), 0.5 * night))
    for i in range(4):
        C.circle(ctx, x + w * (0.1 + 0.28 * i), y + h * 0.63, w * 0.18, C.mixc(C.mixc(tone('plant'), s.ink, 0.25), tone('night'), 0.5 * night))
    C.rect(ctx, x - 10, y + h * 0.8, w + 20, h * 0.25, C.mixc(C.mixc(s.paper, s.muted, 0.4), tone('night'), 0.45 * night))
    glow(ctx, x + w * 0.85, y + h * 0.15, w * 0.9, C.mixc(s.accent, s.paper, 0.4), 0.5 * S['porch'])


def _door(ctx, A, s, t, S):
    """the front door with a letterbox, its frame, and a fanlight over it"""
    G = A['_']
    ph, fl = A['person_h'], A['floor']
    x, dh = G['door'], G['dh']
    dw = dh * 0.44
    night = 1 - S['day']
    fan = (x - dw / 2, fl - dh - ph * 0.22, dw, ph * 0.17)
    look.block(ctx, lambda: C.rrect(ctx, fan[0] - ph * 0.03, fan[1] - ph * 0.03, fan[2] + ph * 0.06, fan[3] + ph * 0.06, ph * 0.01), C.mixc(s.paper, s.muted, 0.1), shadow=False)
    C.rect(ctx, *fan, C.mixc(C.mixc(tone('sky'), s.paper, 0.35), C.mixc(tone('night'), s.primary, 0.3), night))
    with C.clip(ctx, lambda: ctx.rectangle(*fan)):                                               # the porch lamp in it
        glow(ctx, fan[0] + fan[2] * 0.8, fan[1] + fan[3] * 0.3, fan[2] * 0.5, C.mixc(s.accent, s.paper, 0.45), 0.7 * S['porch'])
    for i in range(1, 4):
        C.line(ctx, [(fan[0] + fan[2] / 2, fan[1] + fan[3]), (fan[0] + fan[2] * i / 4, fan[1])], C.mixc(s.paper, s.muted, 0.1), ph * 0.012)
    a = props.door(ctx, x, fl, dh, 0.75 * S['door'], col=C.mixc(s.primary, s.ink, 0.15), frame='paper',
                   beyond=lambda c, box: _outside(c, box, s, t, S), shadow=False)
    k = 1 - C.smooth(C.clamp(S['door'] / 0.4))
    lx, ly = x + dw * 0.02, fl - dh * 0.4

    def slot():
        """the letterbox, at the middle of the shut door"""
        look.block(ctx, lambda: C.rrect(ctx, lx - dw * 0.2, ly - dh * 0.025, dw * 0.4, dh * 0.05, dh * 0.01), C.mixc(s.accent, tone('metal'), 0.4), shadow=False)
        C.rect(ctx, lx - dw * 0.15, ly - dh * 0.006, dw * 0.3, dh * 0.012, C.mixc(s.ink, s.accent, 0.3), dh * 0.004)
    C.group(ctx, slot, k)
    return a


def _sidelight(ctx, A, s, t, S):
    """the tall pane of frosted glass beside the door: the day and the night in it, and its light on the floor with
    the shadows of leaves outside moving in it"""
    G = A['_']
    ph, fl = A['person_h'], A['floor']
    x, dh = G['side'], G['dh']
    w = ph * 0.16
    y0 = fl - dh
    night = 1 - S['day']
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2 - ph * 0.035, y0 - ph * 0.035, w + ph * 0.07, dh + ph * 0.035, ph * 0.01), C.mixc(s.paper, s.muted, 0.12), shadow=False)
    glass = C.mixc(C.mixc(tone('sky'), s.paper, 0.55), C.mixc(tone('night'), s.primary, 0.3), night)
    C.rect(ctx, x - w / 2, y0, w, dh * 0.97, glass)
    with C.clip(ctx, lambda: ctx.rectangle(x - w / 2, y0, w, dh * 0.97)):
        glow(ctx, x + w * 0.2, y0 + dh * 0.12, w * 1.6, C.mixc(s.accent, s.paper, 0.45), 0.6 * S['porch'])  # the porch lamp
        for i in range(6):                                # leaves outside, blurred by the frosting
            lx = x + w * 0.6 * math.sin(t * 0.5 + i * 1.7)
            ly = y0 + dh * (0.15 + 0.14 * i)
            C.circle(ctx, lx, ly, w * 0.45, C.alpha(C.mixc(tone('plant'), s.ink, 0.3), 0.12 * S['day']))
        for i in range(5):
            C.rect(ctx, x - w / 2, y0 + dh * 0.2 * i, w, ph * 0.006, C.alpha(s.paper, 0.4))
    a = 0.14 * S['day']                                    # its light on the floor
    if a > 0.004:
        yb = fl + ph * 0.02
        sk = ph * 0.55
        poly = [(x - w / 2, yb), (x + w / 2, yb), (x + w / 2 + sk * 0.5, yb + ph * 0.42), (x - w / 2 + sk * 0.2, yb + ph * 0.42)]
        ctx.new_path(); C.poly(ctx, poly)
        ctx.set_source(C.lgrad(0, yb, 0, yb + ph * 0.42, [(0, C.alpha(s.paper, a)), (1, C.alpha(s.paper, 0.0))]))
        ctx.fill()
        with C.clip(ctx, lambda: C.poly(ctx, poly)):
            for i in range(4):
                lx = x + w * (0.3 * math.sin(t * 0.6 + i * 2.1)) + i * w * 0.3
                C.circle(ctx, lx, yb + ph * (0.12 + 0.07 * i), w * 0.25, C.alpha(s.ink, 0.04 * S['day']))


def _runner(ctx, A, s, t, S):
    """the runner from the door toward the camera, and the doormat at the door"""
    G = A['_']
    ph, fl = A['person_h'], A['floor']
    H = C.H
    x = G['door']
    w0, w1 = ph * 0.34, ph * 0.34 * (1 + (H - fl) / ph * (1.6 if landscape() else 1.0))
    y0 = fl + ph * 0.2
    run = lambda: C.poly(ctx, [(x - w0, y0), (x + w0, y0), (x + w1, H + 10), (x - w1, H + 10)])
    look.block(ctx, run, C.mixc(s.secondary, s.ink, 0.15), shadow=False)
    with C.clip(ctx, run):
        for k in (0.86, 0.72):
            C.poly(ctx, [(x - w0 * k, y0 + ph * 0.02), (x + w0 * k, y0 + ph * 0.02), (x + w1 * k, H + 10), (x - w1 * k, H + 10)])
            ctx.set_line_width(ph * 0.012); C.src(ctx, C.alpha(s.paper, 0.35)); ctx.stroke()
    mw = ph * 0.52
    look.block(ctx, lambda: C.rrect(ctx, x - mw / 2, fl + ph * 0.025, mw, ph * 0.13, ph * 0.015), C.mixc(tone('wood'), s.accent, 0.4), shadow=False)
    with C.clip(ctx, lambda: C.rrect(ctx, x - mw / 2, fl + ph * 0.025, mw, ph * 0.13, ph * 0.015)):
        for i in range(14):
            C.rect(ctx, x - mw / 2 + i * mw / 14, fl + ph * 0.025, mw / 28, ph * 0.13, C.alpha(s.ink, 0.07))


def _keys(ctx, A, s, t, S):
    """the key hook by the door, the light switch under it; the keys hang there until they leave"""
    ph, fl = A['person_h'], A['floor']
    kx, ky = A['keys']
    look.block(ctx, lambda: C.rrect(ctx, kx - ph * 0.08, ky - ph * 0.05, ph * 0.16, ph * 0.035, ph * 0.008), C.mixc(tone('wood'), s.paper, 0.15), shadow=False)
    C.circle(ctx, kx, ky, ph * 0.008, tone('metal'))
    C.line(ctx, [(kx, ky - ph * 0.01), (kx, ky + ph * 0.012), (kx + ph * 0.008, ky + ph * 0.008)], tone('metal'), ph * 0.006)
    C.group(ctx, lambda: props.keys(ctx, kx, ky, ph * 0.16, t=t, swing=0.0, col='accent'), _gone(S['here'], 0, 6))
    sy = fl - ph * 0.66
    look.block(ctx, lambda: C.rrect(ctx, kx - ph * 0.035, sy - ph * 0.045, ph * 0.07, ph * 0.09, ph * 0.008), C.mixc(s.paper, s.muted, 0.1), shadow=False)
    C.rect(ctx, kx - ph * 0.012, sy - ph * 0.02, ph * 0.024, ph * 0.04, C.mixc(s.paper, s.muted, 0.3), ph * 0.005)


def _mirror(ctx, A, s, t, S):
    """an oval mirror on the wall: a pale reflection of the hall, a sheen across it"""
    x, y, w, h = A['mirror']
    cx, cy = x + w / 2, y + h / 2
    look.block(ctx, lambda: C.oval(ctx, cx, cy, w / 2, h / 2), C.mixc(tone('wood'), s.accent, 0.3), shadow=False)
    glassp = lambda: C.oval(ctx, cx, cy, w / 2 * 0.86, h / 2 * 0.88)
    with C.clip(ctx, glassp):
        ctx.set_source(C.lgrad(0, y, 0, y + h, [(0, C.mixc(tone('wall'), s.paper, 0.5)), (1, C.mixc(tone('wall'), s.ink, 0.1))])); ctx.paint()
        C.rect(ctx, x, y + h * 0.7, w, h * 0.3, C.mixc(tone('wood'), s.paper, 0.4))
        C.poly(ctx, [(x + w * 0.2, y), (x + w * 0.42, y), (x + w * 0.1, y + h), (x - w * 0.12, y + h)]); C.fill(ctx, C.alpha(s.paper, 0.3))


def _console(ctx, A, s, t, S):
    """the console: a chest of drawers, a bowl, a lamp and a vase of tulips that wilt, the mirror over it"""
    G = A['_']
    ph, fl = A['person_h'], A['floor']
    x = G['cons']
    w, h = ph * 0.62, ph * 0.46
    r = props.dresser(ctx, x, fl + ph * 0.03, w, h, 0.0, rows=3)
    top = r['top']
    _mirror(ctx, A, s, t, S)
    look.block(ctx, lambda: C.oval(ctx, x + w * 0.22, top - ph * 0.012, ph * 0.07, ph * 0.02), C.mixc(s.soft, s.ink, 0.2), shadow=False)
    _tulips(ctx, x - w * 0.22, top, ph, s, t, S)


def _tulips(ctx, x, top, ph, s, t, S):
    """a glass vase of three tulips: the stems bow and the heads hang as they wilt, petals fall onto the top"""
    wilt = S['wilt']
    vh = ph * 0.17
    vase = lambda: C.poly(ctx, [(x - ph * 0.03, top - vh), (x + ph * 0.03, top - vh), (x + ph * 0.045, top - vh * 0.25), (x + ph * 0.035, top), (x - ph * 0.035, top), (x - ph * 0.045, top - vh * 0.25)])
    look.block(ctx, vase, C.alpha(C.mixc(tone('sky'), s.paper, 0.5), 0.85), shadow=False)
    with C.clip(ctx, vase):
        C.rect(ctx, x - ph * 0.06, top - vh * 0.5, ph * 0.12, vh * 0.5, C.alpha(C.mixc(tone('sky'), s.primary, 0.2), 0.4 * (1 - 0.6 * wilt)))
    cols = (s.accent, tone('alarm'), C.mixc(s.accent, s.soft, 0.5))
    for i, q in enumerate((-1, 0, 1)):
        sway = 0.035 * math.sin(t * 0.8 + i * 2.0)
        L = ph * (0.36 - 0.05 * abs(q))
        bend = (q if q else 0.6) * (0.3 + 2.0 * wilt * wilt)      # how far the stem has bowed, out from the middle
        px, py = x + q * ph * 0.008, top - vh * 0.7
        path = [(px, py)]
        ang = q * 0.28 + sway
        for j in range(1, 13):
            u = j / 12
            a = ang + bend * u ** 2.2
            px += math.sin(a) * L / 12
            py -= math.cos(a) * L / 12
            path.append((px, py))
        C.line(ctx, path, C.mixc(tone('plant'), s.ink, 0.15 + 0.25 * wilt), ph * 0.009)
        lx, ly = path[3]
        with C.at(ctx, lx, ly, rot=(q if q else 1) * (0.5 + 0.9 * wilt) + sway):     # a leaf off the stem, flopping as it wilts
            look.block(ctx, lambda: (ctx.move_to(0, 0), ctx.curve_to(ph * 0.03, -ph * 0.02, ph * 0.03, -ph * 0.08, 0, -ph * 0.11),
                                     ctx.curve_to(-ph * 0.01, -ph * 0.07, -ph * 0.01, -ph * 0.02, 0, 0), ctx.close_path()),
                       C.mixc(tone('plant'), s.ink, 0.05 + 0.25 * wilt), shadow=False)
        hx, hy = path[-1]
        with C.at(ctx, hx, hy, rot=ang + bend):
            col = C.mixc(cols[i], s.muted, 0.4 * wilt)
            hs = ph * 0.032
            open_ = 0.15 + 0.5 * wilt                    # the petals loosen as it goes over
            look.block(ctx, lambda: (ctx.move_to(-hs * (0.8 + open_), -hs * 1.8), ctx.line_to(-hs * 0.5, -hs * 1.25),
                                     ctx.line_to(0, -hs * 1.9), ctx.line_to(hs * 0.5, -hs * 1.25), ctx.line_to(hs * (0.8 + open_), -hs * 1.8),
                                     ctx.curve_to(hs * 1.1, -hs * 0.6, hs * 0.6, 0, 0, 0), ctx.curve_to(-hs * 0.6, 0, -hs * 1.1, -hs * 0.6, -hs * (0.8 + open_), -hs * 1.8),
                                     ctx.close_path()), col, shadow=False)
            C.line(ctx, [(0, -hs * 0.2), (0, -hs * 1.4)], C.alpha(s.ink, 0.12), ph * 0.004)
    for i, q in pieces(7, wilt):                          # fallen petals
        px = x + ph * (0.09 * math.sin(i * 2.4) + 0.06 * (i % 3 - 1)) * q
        with C.at(ctx, px, top - ph * 0.004 - ph * 0.26 * (1 - q), rot=0.5 * math.sin(i * 1.3) + 2 * (1 - q), scale=min(1.0, q * 3)):
            C.oval(ctx, 0, 0, ph * 0.02, ph * 0.007); C.fill(ctx, C.mixc(cols[i % 3], s.muted, 0.45))


def _umbrellas(ctx, A, s, t, S):
    """an umbrella stand by the door, two umbrellas in it until one goes with them"""
    G = A['_']
    ph, fl = A['person_h'], A['floor']
    x = G['umb']
    y = fl + ph * 0.05
    for i, (dx, col, h) in enumerate(((-0.025, 'accent', 0.5), (0.03, 'primary', 0.46))):
        k = _gone(S['here'], 4, 6) if i == 1 else 1.0
        with C.at(ctx, x + dx * ph, y - ph * (0.03 + 0.2 * (1 - k)), rot=dx * 3):          # lifted out of the stand
            C.group(ctx, lambda: props.umbrella(ctx, 0, 0, ph * h, open_=0.0, col=col, tip_down=True, shadow=False), k)
    sh = ph * 0.26
    stand = lambda: C.poly(ctx, [(x - ph * 0.07, y - sh), (x + ph * 0.07, y - sh), (x + ph * 0.06, y), (x - ph * 0.06, y)])
    look.block(ctx, stand, C.mixc(s.soft, s.ink, 0.15))
    props._shade(ctx, stand, x - ph * 0.07, 0, x + ph * 0.08, 0, 0.18)
    C.rect(ctx, x - ph * 0.072, y - sh, ph * 0.144, ph * 0.018, C.mixc(s.soft, s.paper, 0.2), ph * 0.006)


def _bench(ctx, A, s, t, S):
    """a hall bench against the wall: a cushioned seat on a shelf of shoes, the pairs that go when they leave"""
    G = A['_']
    ph = A['person_h']
    x, top = A['bench']
    y = G['bfoot']
    w = ph * (0.62 if landscape() else 0.5)
    wood = C.mixc(tone('wood'), s.paper, 0.1)
    for q in (-1, 1):
        look.block(ctx, lambda q=q: C.rrect(ctx, x + q * w / 2 - ph * 0.03 - (0 if q < 0 else -ph * 0.0), top, ph * 0.035, y - top, ph * 0.008), C.mixc(wood, s.ink, 0.15), shadow=False)
    C.rect(ctx, x - w / 2, y - ph * 0.06, w, ph * 0.02, C.mixc(wood, s.ink, 0.1))         # the shoe shelf
    pairs = ((-0.28, 'paper', 'primary', 0), (0.0, 'accent', 'ink', 5), (0.26, 'soft', 'secondary', -1))
    for dx, col, trim, gone_i in pairs:
        k = _gone(S['here'], gone_i, 6) if gone_i >= 0 else 1.0
        C.group(ctx, lambda: props.sneakers(ctx, x + dx * w + ph * 0.03, y - ph * 0.045, ph * 0.13, col=col, trim=trim, shadow=False), k)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2 - ph * 0.01, top, w + ph * 0.02, ph * 0.04, ph * 0.01), wood, shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2 + ph * 0.01, top - ph * 0.035, w - ph * 0.02, ph * 0.04, ph * 0.018), C.mixc(s.primary, s.paper, 0.35), shadow=False)
    C.soft_shadow(ctx, x, y, w * 0.6, ph * 0.02, 0.15)


def _post(ctx, A, s, t, S):
    """the post on the mat: letters, a postcard, a magazine and a small parcel, each dropping through the letterbox
    and landing a little across the last (post 0..1: how many have come)"""
    G = A['_']
    ph, fl = A['person_h'], A['floor']
    x, dh = G['door'], G['dh']
    dw = dh * 0.44
    n = 9
    for i in range(n):
        k = C.clamp((S['post'] - i * 0.1) / 0.2)           # 0: not yet, 0..1: falling, 1: on the mat
        if k <= 0:
            continue
        lx = x + ph * (0.04 + 0.16 * math.sin(i * 2.7) + 0.06 * (i % 3 - 1)) * (1 if i % 2 else 0.7)
        ly = fl + ph * (0.08 + 0.03 * math.cos(i * 1.9))
        ang = 0.9 * math.sin(i * 1.7 + 0.4)
        kind = ('letter', 'letter', 'card', 'letter', 'magazine', 'letter', 'parcel', 'letter', 'letter')[i]
        px, py = C.mix(x + dw * 0.02, lx, k), C.mix(fl - dh * 0.4, ly - ph * 0.004 * (i // 3), k * k)      # out of the slot,
        lie = C.smooth(C.clamp(k * 2 - 1))                                       # turning as it falls, flat on the mat
        with C.at(ctx, px, py, sx=1.0, sy=1 - 0.58 * lie):
            with C.at(ctx, 0, 0, rot=ang * (k + 0.8 * math.sin(k * math.pi)), scale=0.7 + 0.3 * C.clamp(k * 3)):
                C.group(ctx, lambda: _letter(ctx, ph, s, kind, i, flat=k), C.clamp(k * 5))


def _letter(ctx, ph, s, kind, i, flat=1.0):
    """one piece of post centred on (0, 0): an envelope with its flap, a postcard, a rolled-flat magazine, a parcel"""
    if kind == 'parcel':
        props.parcel(ctx, 0, ph * 0.04, ph * 0.16, ph * 0.1, label=True, shadow=False)
        return
    w, h = ph * (0.14 if kind != 'magazine' else 0.17), ph * (0.08 if kind != 'magazine' else 0.12)
    col = {'letter': (s.paper, C.mixc(s.paper, s.soft, 0.4), C.mixc(s.paper, s.accent, 0.25))[i % 3], 'card': C.mixc(s.secondary, s.paper, 0.4),
           'magazine': C.mixc(s.primary, s.paper, 0.2)}[kind]
    look.block(ctx, lambda: C.rrect(ctx, -w / 2, -h / 2, w, h, ph * 0.004), col, shadow=False)
    if kind == 'letter':
        C.line(ctx, [(-w / 2, -h / 2), (0, h * 0.05), (w / 2, -h / 2)], C.alpha(s.ink, 0.18), ph * 0.003)
        C.rect(ctx, w * 0.28, -h * 0.38, w * 0.14, h * 0.28, C.mixc(s.accent, s.primary, 0.5))
    elif kind == 'card':
        C.rect(ctx, -w * 0.45, -h * 0.4, w * 0.4, h * 0.8, C.mixc(tone('sky'), s.primary, 0.3), ph * 0.002)
    else:
        for q in range(3):
            C.rect(ctx, -w * 0.4, -h * 0.3 + q * h * 0.2, w * 0.8, h * 0.06, C.alpha(s.paper, 0.6))


def _suitcase(ctx, A, s, t, S):
    """the packed suitcase by the door: it goes with them, and comes back in the doorway at the end"""
    G = A['_']
    ph, fl = A['person_h'], A['floor']
    x = G['door']
    C.group(ctx, lambda: props.suitcase(ctx, x + ph * 0.42, fl + ph * 0.06, ph * 0.38, col='secondary', shadow=True), _gone(S['here'], 5, 6))
    if S['back'] > 0.004:
        C.group(ctx, lambda: props.suitcase(ctx, x + ph * 0.08, fl + ph * 0.04, ph * 0.38, col='secondary', handle=1.0, shadow=True), S['back'])


def front(ctx, t, dial=0.0, **o):
    """dust turning in the side light's beam, in front of everyone"""
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    S = _story(d, o)
    ph, fl = A['person_h'], A['floor']
    x = G['side']
    if S['day'] > 0.05:
        amb.specks(ctx, t, n=12, seed=4, col=C.mixc(s.paper, s.accent, 0.2), box=(x - ph * 0.2, fl - ph * 1.0, ph * 0.6, ph * 1.3),
                   size=(1.2, 3.0), speed=(3, 8), alpha=(0.15 * S['day'], 0.4 * S['day']))
