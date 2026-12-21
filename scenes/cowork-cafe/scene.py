"""Co-working cafe: a table by a big window to the street, a laptop, a cup, pendant lamps, a counter at the back.

The film sits its person on `seat` (the bottom of the chest, behind the table) facing the camera, the laptop's lid
toward us. dial 0: an empty cafe in the morning. dial 1: night outside, the lamps on, every other table taken (plain
heads), cups piling up. battery(dial) gives the laptop's charge for the film's own widget. Anchors: seat, laptop
(the middle of the lid's back), screen (the lid's back, a box), cup, table (x, y of its top), window (box), counter
(x, y of its top), floor, person_h. Options: lid (0..1).
"""
from motionkit import core as C, extras, look, props
from motionkit.scenes import tone, fit, landscape, come

STANDINS = {'seat': 'bust'}


def battery(dial):
    """the laptop's charge for this dial: full in the morning, 5 % by the end"""
    return 1.0 - 0.95 * C.smooth(C.clamp(dial))


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        fl, ph = H * 0.84, H * 0.44
        tx, tw = W * 0.46, W * 0.3
        win = (W * 0.31, H * 0.34, W * 0.44, H * 0.42)
        cnt = (W * 0.7, W * 1.02)
        others = ((W * 0.1, 0.72), (W * 0.84, 0.8))
        lamps = (W * 0.2, W * 0.46, W * 0.72, W * 0.92)
    else:
        fl, ph = H * 0.74, H * 0.3
        tx, tw = W * 0.46, W * 0.62
        win = (W * 0.4, H * 0.3, W * 0.66, H * 0.26)
        cnt = (W * 0.8, W * 1.1)
        others = ((W * 0.02, 0.7), (W * 0.98, 0.74))
        lamps = (W * 0.18, W * 0.5, W * 0.84)
    th = ph * 0.52
    top = fl - th
    A = {'floor': fl, 'person_h': ph, 'table': (tx, top), 'seat': (tx + tw * 0.08, top + ph * 0.02), 'cup': (tx - tw * 0.3, top),
         'laptop': (tx + tw * 0.08, top - tw * 0.03 - tw * 0.36 * 0.31), 'window': (win[0] - win[2] / 2, win[1] - win[3] / 2, win[2], win[3]),
         'counter': ((cnt[0] + min(cnt[1], W)) / 2, fl - ph * 0.62)}
    lw = tw * 0.36
    A['screen'] = (tx + tw * 0.08 - lw * 0.44, top - lw * 0.03 - lw * 0.62 * 0.92, lw * 0.88, lw * 0.62 * 0.84)
    A['laptop'] = (tx + tw * 0.08, top - lw * 0.03 - lw * 0.31)
    A['_'] = {'tw': tw, 'th': th, 'win': win, 'cnt': cnt, 'others': others, 'lamps': lamps, 'lw': lw}
    return A


def framings():
    """camera keys: wide (the cafe), close (the table), insert (the laptop's lid)"""
    A = layout()
    tx, top = A['table']
    tw, lw = A['_']['tw'], A['_']['lw']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'close': fit(min(1.9, C.W / (tw * 1.15)), tx, top - A['person_h'] * 0.3),
            'insert': fit(min(3.4, C.W / (lw * 1.7)), A['laptop'][0], A['laptop'][1])}


def back(ctx, t, dial=0.0, **o):
    """the wall, the big window to the street, the counter with its machine, the pendant lamps, the other tables"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.clamp(dial)
    n = C.smooth(C.clamp((d - 0.25) / 0.6))
    fl, ph = A['floor'], A['person_h']
    G = A['_']
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, C.mixc(C.mixc(tone('wall'), tone('wood'), 0.12), tone('night'), 0.55 * n))
        C.rect(ctx, -300, fl - ph * 0.62, W + 600, ph * 0.62, C.mixc(C.mixc(tone('wood'), s.ink, 0.15), tone('night'), 0.5 * n))      # wainscot
        C.rect(ctx, -300, fl - ph * 0.64, W + 600, ph * 0.03, C.mixc(C.mixc(tone('wood'), s.paper, 0.2), tone('night'), 0.5 * n))
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, C.mixc(tone('floor'), s.ink, 0.12 + 0.35 * n))
        for k in range(-3, 24):                                # floor tiles
            C.line(ctx, [(k * ph * 0.42, fl), (k * ph * 0.42 - ph * 0.2, H + 50)], C.alpha(s.ink, 0.07), 3)
    wx, wy, ww, wh = G['win']
    props.window(ctx, wx, wy, ww, wh, night=n, t=t, curtains=None)
    # the counter at the back with the machine, cups and a small plant
    c0, c1 = G['cnt']
    a = props.counter(ctx, c0, c1, fl, ph * 0.62, col='primary')
    props.coffee_machine(ctx, c0 + ph * 0.3, a['top'], ph * 0.34, pot=1.0 - 0.7 * d, t=t)
    for i in range(3):
        props.cup(ctx, c0 + ph * (0.62 + 0.13 * i), a['top'], ph * 0.08, ('paper', 'accent', 'soft')[i], steam=0.0)
    props.plant(ctx, min(c1, W) - ph * 0.2, a['top'], ph * 0.3, 'leafy', t=t, shadow=False)
    props.shelf_unit(ctx, (c0 + min(c1, W)) / 2 + ph * 0.1, fl - ph * 0.95, ph * 0.75, ph * 0.42, rows=2, stock=1.0, seed=4, tags=False, shadow=False) if landscape() else None
    # the other tables: empty in the morning, a plain head at each by the end
    for i, (ox, k) in enumerate(G['others']):
        oh = ph * 0.5 * k
        yf = fl - ph * 0.04
        sx, st = ox - G['tw'] * 0.02 * k, ph * 0.3 * k            # the stool behind the table, and its height
        g = C.out_back(come(d, (1.0 + i * 0.7) / 2.6, 0.14))
        props.stool(ctx, sx, yf, st)
        if g > 0.01:
            with C.grow_from(ctx, sx, yf, g):
                extras.sitter(ctx, sx, yf - st, ph * 0.92 * k, C.mixc(extras.clothes(i + 1), tone('night'), 0.25 * n), t, i, 'down', drop=st / (ph * 0.92 * k))
        b = props.cafe_table(ctx, ox, yf, G['tw'] * 0.55 * k, oh)
        if g > 0.01:
            with C.grow_from(ctx, ox - G['tw'] * 0.1 * k, b['top'], g):
                props.laptop(ctx, ox - G['tw'] * 0.1 * k, b['top'], G['tw'] * 0.2 * k, back=True)
        props.cup(ctx, ox + G['tw'] * 0.18 * k, b['top'], ph * 0.07 * k, ('accent', 'secondary')[i], steam=0.6 * d, t=t + i)
    for i, lx in enumerate(G['lamps']):
        props.pendant(ctx, lx, -20, H * (0.15 if landscape() else 0.1) + 20, ph * 0.2, lit=0.25 + 0.75 * n, col=('accent', 'primary', 'secondary', 'accent')[i], t=t)
    if n > 0.01:
        with C.bleed():
            C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(C.shade(tone('night'), -0.5), 0.16 * n))


def front(ctx, t, dial=0.0, **o):
    """the film's table in front of its person: the laptop with its lid toward us, the cup, more cups with the dial"""
    A = layout()
    s = look.S()
    d = C.clamp(dial)
    G = A['_']
    tx, top = A['table']
    tw, ph = G['tw'], A['person_h']
    with C.bleed():
        props.stool(ctx, tx + tw * 0.62, A['floor'] + ph * 0.02, G['th'] * 0.86, col='accent')
        props.cafe_table(ctx, tx, A['floor'] + ph * 0.02, tw, G['th'] + ph * 0.02)
    props.laptop(ctx, tx + tw * 0.08, top, G['lw'], back=True, lid=o.get('lid', 1.0))
    cx, cy = A['cup']
    props.cup(ctx, cx, cy, ph * 0.1, 'paper', kind='paper', steam=1.0 - 0.8 * d, t=t)
    for i in range(3):                                         # the empties arrive one by one
        g = C.out_back(come(d, (1.3 + i * 0.7) / 3.4, 0.12))
        if g > 0.01:
            ex = cx + ph * (0.13 + 0.11 * i)
            with C.grow_from(ctx, ex, cy, g):
                props.cup(ctx, ex, cy, ph * (0.085 - 0.006 * i), ('accent', 'soft', 'secondary')[i], kind='paper' if i % 2 else 'mug', steam=0.0)
