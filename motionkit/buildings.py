"""Buildings and street furniture in the film's look: a house, a shop, an apartment block, an office tower, a skyline,
trees, a street lamp, a traffic light, a road sign, a bus stop, a bench, a fence, a road seen from the side.

    from motionkit import buildings as B
    A = B.house(ctx, x, ground, 520, light=night)          # anchors: A['door'], A['step'], A['windows'] ...
    B.shop(ctx, x, ground, 600, person_h=420)               # the awning clears a person of that height
    B.skyline(ctx, 0, C.W, horizon, 300, seed=3, lit=night, t=t)
    B.road(ctx, ground, 150, scroll=dist)                   # kerb, asphalt, dashes that move with the distance

    python -m motionkit.buildings --sheet out/buildings.png      # every piece, day and night, in the default brand

x, y is the point on the ground under the middle of the thing; sizes are in pixels. `lit` (0 day .. 1 night) turns the
windows and lamps on, each on its own clock, so a held shot lives. Everything returns anchors (doors, blank sign
boxes, where a person stands) and writes no words: the film puts its own text into the boxes.
"""
import math
from . import core as C
from . import look
from .vehicles import _rpoly, _tone, _glow


def _warm():
    """the light of a lamp or a lit window: the brand's accent, pale. A brand may name it `lit_window` (daynight does, so it stays bright while the walls sink)"""
    s = look.S()
    return s.colors.get('lit_window') or C.mixc(s.accent, s.paper, 0.45)


def at_night(col, lit, k=0.5):
    """a colour as it looks outdoors at that hour: itself by day (lit 0), sunk toward the night's own colour by night (lit 1),
    so what glows is the lamps and the windows and not the walls. k is how deep it sinks"""
    s = look.S()
    c = s.col(col)
    return C.mixc(c, C.mixc(_tone('night'), s.ink, 0.35), k * C.clamp(lit))


def _pane(ctx, x, y, w, h, lit=0.0, on=1.0, r=None, bars=True, t=0.0, seed=0):
    """one window: a frame, glass that is the sky of the hour, or warm when lit and on, glazing bars, a sill"""
    s = look.S()
    day = at_night(C.mixc(_tone('sky'), s.ink, 0.25), lit, 0.72)
    k = C.clamp(lit) * on * (0.92 + 0.08 * C.wob(t, 0.23, seed))
    glass = C.mixc(day, _warm(), k)
    r = w * 0.08 if r is None else r
    look.block(ctx, lambda: C.rrect(ctx, x - w * 0.07, y - w * 0.07, w * 1.14, h + w * 0.14, r * 1.4), at_night(C.mixc(s.paper, s.muted, 0.12), lit), shadow=False)
    C.rect(ctx, x, y, w, h, glass, r)
    if k < 0.5 and lit < 0.99:                                # a pale reflection by day
        with C.clip(ctx, lambda: C.rrect(ctx, x, y, w, h, r)):
            C.poly(ctx, [(x + w * 0.1, y + h), (x + w * 0.5, y), (x + w * 0.72, y), (x + w * 0.32, y + h)])
            C.fill(ctx, C.alpha(s.paper, 0.16 * (1 - 2 * k) * (1 - C.clamp(lit))))
    if bars:
        frame = at_night(C.mixc(s.paper, s.muted, 0.12), lit)
        C.rect(ctx, x + w / 2 - w * 0.025, y, w * 0.05, h, frame)
        C.rect(ctx, x, y + h * 0.5 - w * 0.025, w, w * 0.05, frame)
    C.rect(ctx, x - w * 0.12, y + h + w * 0.05, w * 1.24, w * 0.08, at_night(C.mixc(s.paper, s.muted, 0.3), lit), w * 0.02)
    return k


def _on(seed, i, frac):
    """is window i lit? a steady choice per window, so the same seed gives the same building"""
    return 1.0 if (math.sin(i * 12.9898 + seed * 78.233) * 43758.5453) % 1.0 < frac else 0.0


def house(ctx, x, y, w, col='paper', roof='primary', door='accent', lit=0.0, door_open=0.0, chimney=True, t=0.0,
          flip=False, shadow=True):
    """A small house on the ground at (x, y), w wide: a gabled roof with eaves, a door with a step and a porch lamp,
    two windows, a chimney with slow smoke. Make w about 3.3 times a person's height so the door clears them. lit 0..1 turns the windows and the lamp on; door_open 0..1 swings the door
    and shows the lit hall. By night the walls and the roof sink into the dark round their lights. flip puts the door on the other side. Returns anchors: door (box), step (where a visitor
    stands), windows [(box)], peak, chimney, lamp, wall (box)."""
    s = look.S()
    f = -1 if flip else 1
    h = w * 0.5                                               # the wall's height
    wall = (x - w / 2, y - h, w, h)
    wc = at_night(col, lit)
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.62, w * 0.03, 0.22)
    rc = at_night(roof, lit)
    peak = (x, y - h - w * 0.36)
    if chimney:
        cx = x - f * w * 0.27
        ch = (cx - w * 0.045, y - h - w * 0.3, w * 0.09, w * 0.3)
        for i in range(3):                                    # smoke: three soft puffs rising and thinning, each on its own clock
            p = (t * 0.22 + i / 3) % 1.0
            C.circle(ctx, cx + w * 0.05 * math.sin(p * 4 + i) + w * 0.06 * p, ch[1] - w * 0.03 - p * w * 0.24, w * (0.03 + 0.035 * p), C.alpha(at_night('paper', lit), 0.5 * (1 - p) * C.clamp(p * 6)))
        look.block(ctx, lambda: C.rrect(ctx, *ch, w * 0.008), C.mixc(wc, s.ink, 0.3), shadow=False)
        C.rect(ctx, ch[0] - w * 0.012, ch[1], ch[2] + w * 0.024, w * 0.03, C.mixc(wc, s.ink, 0.45), w * 0.008)
    look.block(ctx, lambda: C.rrect(ctx, wall[0], wall[1] - 2, wall[2], wall[3] + 2, 0), wc, shadow=False)
    with C.clip(ctx, lambda: ctx.rectangle(*wall)):
        ctx.set_source(C.lgrad(0, wall[1], 0, y, [(0, C.alpha(s.ink, 0.14)), (0.25, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, 0.06))]))
        ctx.rectangle(*wall); ctx.fill()
        C.rect(ctx, wall[0], y - w * 0.035, w, w * 0.035, C.mixc(wc, s.ink, 0.28))                # the plinth
    gable = [(x - w * 0.58, y - h + w * 0.01), (peak[0], peak[1]), (x + w * 0.58, y - h + w * 0.01)]
    look.block(ctx, lambda: _rpoly(ctx, gable, w * 0.02), rc, shadow=False)
    with C.clip(ctx, lambda: _rpoly(ctx, gable, w * 0.02)):
        for i in range(1, 6):                                 # rows of tiles
            yy = peak[1] + (y - h - peak[1]) * i / 5.5
            C.line(ctx, [(x - w, yy), (x + w, yy)], C.alpha(s.ink, 0.1), w * 0.006)
        C.rect(ctx, x - w, y - h - w * 0.022, 2 * w, w * 0.04, C.mixc(rc, s.ink, 0.3))            # the eave's shade
    # the door, on its side
    dw, dh = w * 0.17, w * 0.33
    dx = x + f * w * 0.2 - dw / 2
    dbox = (dx, y - dh, dw, dh)
    dc = at_night(door, lit, 0.35)      # the porch lamp is on it
    op = C.smooth(C.clamp(door_open))
    look.block(ctx, lambda: C.rrect(ctx, dx - w * 0.015, y - dh - w * 0.015, dw + w * 0.03, dh + w * 0.015, w * 0.012), at_night(C.mixc(s.paper, s.muted, 0.12), lit, 0.35), shadow=False)
    C.rect(ctx, dx, y - dh, dw, dh, C.mixc(C.mixc(s.ink, wc, 0.2), _warm(), 0.75 * max(op, 0.0)))      # the hall behind it
    leaf = dw * (1 - 0.8 * op)
    C.rect(ctx, dx, y - dh, leaf, dh, dc)
    C.rect(ctx, dx + leaf * 0.16, y - dh + dh * 0.08, leaf * 0.68, dh * 0.34, C.alpha(s.ink, 0.12), leaf * 0.06)
    C.rect(ctx, dx + leaf * 0.16, y - dh + dh * 0.5, leaf * 0.68, dh * 0.4, C.alpha(s.ink, 0.12), leaf * 0.06)
    C.circle(ctx, dx + leaf * 0.86, y - dh * 0.48, w * 0.008, _tone('metal'))
    step = (dx - w * 0.03, y - w * 0.022, dw + w * 0.06, w * 0.022)
    C.rect(ctx, *step, at_night(C.mixc(s.paper, s.muted, 0.4), lit), w * 0.004)
    lamp = (dx + dw + w * 0.045 if f > 0 else dx - w * 0.045, y - dh * 0.86)
    C.rect(ctx, lamp[0] - w * 0.012, lamp[1] - w * 0.02, w * 0.024, w * 0.04, C.mixc(C.mixc(s.ink, s.muted, 0.3), _warm(), C.clamp(lit)), w * 0.006)
    # two windows on the other side of the wall
    wins = []
    ww, wh = w * 0.15, w * 0.19
    for i, ux in enumerate((-0.3, -0.06)):
        wx = x + f * ux * w - ww / 2
        b = (wx, y - h * 0.74, ww, wh)
        _pane(ctx, *b, lit=lit, on=1.0, t=t, seed=i + 3)
        wins.append(b)
    if lit > 0.01:
        _glow(ctx, lamp[0], lamp[1], w * 0.14, _warm(), 0.45 * lit)
    return {'door': dbox, 'step': (dx + dw / 2, y), 'windows': wins, 'peak': peak, 'wall': wall, 'lamp': lamp,
            'chimney': (x - f * w * 0.27, y - h - w * 0.3), 'visitor': (dx + dw / 2 + f * dw * 1.15, y)}


def shop(ctx, x, y, w, col='soft', awning='primary', person_h=None, lit=0.0, stripes=True, t=0.0, shadow=True):
    """A shopfront on the ground at (x, y), w wide: a big display window, a glass door, a blank sign board and a
    striped awning that hangs above the head of a person person_h tall plus a hand (docs/RULES.md, Places). lit 0..1
    lights the window. Returns anchors: sign (box for the film's words), window (box for the film's goods), door (box),
    step, awning_y (its lowest edge), top."""
    s = look.S()
    ph = person_h or w * 0.62
    clear = ph * 1.14                                         # the awning's lowest edge: the head plus a hand
    h = clear + w * 0.34
    wc = at_night(col, lit)
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.6, w * 0.03, 0.22)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - h, w, h, w * 0.01), wc, shadow=False)
    C.rect(ctx, x - w / 2 - w * 0.015, y - h - w * 0.02, w * 1.03, w * 0.045, C.mixc(wc, s.ink, 0.3), w * 0.008)   # the cornice
    C.rect(ctx, x - w / 2, y - w * 0.07, w, w * 0.07, C.mixc(wc, s.ink, 0.28))                                     # the stall riser
    sign = (x - w * 0.42, y - h + w * 0.05, w * 0.84, w * 0.14)
    look.block(ctx, lambda: C.rrect(ctx, *sign, w * 0.015), at_night('paper', lit, 0.2), shadow=False)
    k = C.clamp(lit) * (0.94 + 0.06 * C.wob(t, 0.3))
    glass = C.mixc(at_night(C.mixc(_tone('sky'), s.ink, 0.25), lit, 0.72), _warm(), k)
    win = (x - w * 0.43, y - clear + w * 0.02, w * 0.52, clear - w * 0.11)
    door = (x + w * 0.17, y - clear + w * 0.02, w * 0.24, clear - w * 0.02)
    frame = at_night(C.mixc(s.paper, s.muted, 0.12), lit)
    for b in (win, door):
        look.block(ctx, lambda b=b: C.rrect(ctx, b[0] - w * 0.014, b[1] - w * 0.014, b[2] + w * 0.028, b[3] + w * (0.028 if b is win else 0.014), w * 0.012 if b is win else 0), frame, shadow=False)
        C.rect(ctx, *b, glass, w * 0.006)
        if k < 0.5:
            with C.clip(ctx, lambda b=b: ctx.rectangle(*b)):
                C.poly(ctx, [(b[0] + b[2] * 0.1, b[1] + b[3]), (b[0] + b[2] * 0.42, b[1]), (b[0] + b[2] * 0.6, b[1]), (b[0] + b[2] * 0.28, b[1] + b[3])])
                C.fill(ctx, C.alpha(s.paper, 0.15 * (1 - 2 * k)))
    C.rect(ctx, door[0], y - w * 0.05, door[2], w * 0.05, frame)                                        # the door's kick plate
    C.rect(ctx, door[0] + w * 0.02, y - clear * 0.52, w * 0.012, clear * 0.16, _tone('metal'), w * 0.006)
    # the awning: a sloped canopy with a scalloped valance, its lowest point at `clear`
    ac, white = at_night(awning, lit, 0.4), at_night('paper', lit, 0.4)
    ay0, ay1 = y - clear - w * 0.13, y - clear - w * 0.035
    ax0, ax1 = x - w * 0.5, x + w * 0.5
    out = w * 0.03
    can = [(ax0, ay0), (ax1, ay0), (ax1 + out, ay1), (ax0 - out, ay1)]
    look.block(ctx, lambda: C.poly(ctx, can), ac, shadow=False)
    n = 10
    if stripes:
        with C.clip(ctx, lambda: C.poly(ctx, can)):
            for i in range(0, n, 2):
                a0, a1 = i / n, (i + 1) / n
                C.poly(ctx, [(ax0 + (ax1 - ax0) * a0, ay0), (ax0 + (ax1 - ax0) * a1, ay0),
                             (ax0 - out + (ax1 - ax0 + 2 * out) * a1, ay1), (ax0 - out + (ax1 - ax0 + 2 * out) * a0, ay1)])
                C.fill(ctx, C.alpha(white, 0.85))
    sw = (ax1 - ax0 + 2 * out) / n
    for i in range(n):                                        # the valance's scallops, swaying a little
        sx = ax0 - out + sw * i
        dy = w * 0.004 * C.wob(t, 0.35, i)
        colr = C.mixc(ac, s.ink, 0.12) if (i % 2 or not stripes) else C.mixc(white, s.ink, 0.1)
        ctx.new_path(); ctx.move_to(sx, ay1 - 1); ctx.line_to(sx + sw, ay1 - 1)
        ctx.line_to(sx + sw, ay1 + w * 0.012); ctx.curve_to(sx + sw, ay1 + w * 0.04 + dy, sx, ay1 + w * 0.04 + dy, sx, ay1 + w * 0.012)
        ctx.close_path(); C.fill(ctx, colr)
    if lit > 0.01:
        _glow(ctx, win[0] + win[2] / 2, win[1] + win[3] * 0.6, w * 0.5, _warm(), 0.22 * lit)
    return {'sign': sign, 'window': win, 'door': door, 'step': (door[0] + door[2] / 2, y), 'awning_y': y - clear,
            'top': y - h, 'customer': (win[0] + win[2] * 0.5, y)}


def apartment(ctx, x, y, w, h, col='soft', floors=5, cols=4, lit=0.0, frac=0.6, seed=1, balconies=True, t=0.0, shadow=True):
    """An apartment block on the ground at (x, y), w wide and h tall: a grid of windows (floors x cols), a balcony
    under every other one, an entrance with a canopy, a roof parapet with a water tank. lit 0..1 is the night; frac the
    share of flats with the light on (chosen by seed, each flickering on its own clock). Returns anchors: door (box),
    step, windows [(box)], roof (y), wall (box)."""
    s = look.S()
    wc = at_night(col, lit)
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.6, w * 0.035, 0.22)
    x0 = x - w / 2
    tk = (x0 + w * 0.62, y - h - w * 0.16, w * 0.2, w * 0.13)                                    # the water tank
    for lx in (tk[0] + tk[2] * 0.15, tk[0] + tk[2] * 0.85):
        C.line(ctx, [(lx, tk[1] + tk[3]), (lx, y - h)], C.mixc(s.ink, s.muted, 0.3), w * 0.012)
    look.block(ctx, lambda: C.rrect(ctx, *tk, w * 0.02), C.mixc(wc, s.ink, 0.3), shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, x0, y - h, w, h, w * 0.012), wc, shadow=False)
    with C.clip(ctx, lambda: ctx.rectangle(x0, y - h, w, h)):
        ctx.set_source(C.lgrad(x0, 0, x0 + w, 0, [(0, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, 0.12))]))
        ctx.rectangle(x0, y - h, w, h); ctx.fill()
    C.rect(ctx, x0 - w * 0.02, y - h - w * 0.02, w * 1.04, w * 0.05, C.mixc(wc, s.ink, 0.3), w * 0.008)   # the parapet
    base = w * 0.3                                            # the ground floor's height
    fh = (h - base - w * 0.06) / floors
    cw = w / cols
    ww, wh = cw * 0.5, fh * 0.56
    wins = []
    for r in range(floors):
        for c in range(cols):
            i = r * cols + c
            b = (x0 + cw * c + (cw - ww) / 2, y - h + w * 0.07 + fh * r + (fh - wh) * 0.3, ww, wh)
            _pane(ctx, *b, lit=lit, on=_on(seed, i, frac), bars=False, t=t, seed=i)
            wins.append(b)
            if balconies and (r + c) % 2 == 0:
                by = b[1] + wh + cw * 0.02
                look.block(ctx, lambda b=b, by=by: C.rrect(ctx, b[0] - ww * 0.22, by, ww * 1.44, fh * 0.2, cw * 0.02), C.mixc(wc, s.ink, 0.22), shadow=False)
                for q in range(5):
                    C.line(ctx, [(b[0] - ww * 0.14 + ww * 1.28 * q / 4, by + fh * 0.04), (b[0] - ww * 0.14 + ww * 1.28 * q / 4, by + fh * 0.17)], C.alpha(s.ink, 0.16), cw * 0.012)
    dw, dh = w * 0.2, base * 0.72
    door = (x - dw / 2, y - dh, dw, dh)
    look.block(ctx, lambda: C.rrect(ctx, door[0] - w * 0.012, door[1] - w * 0.012, dw + w * 0.024, dh + w * 0.012, w * 0.01), at_night(C.mixc(s.paper, s.muted, 0.12), lit), shadow=False)
    C.rect(ctx, *door, C.mixc(C.mixc(_tone('sky'), s.ink, 0.3), _warm(), 0.8 * C.clamp(lit)))
    C.rect(ctx, x - w * 0.004, door[1], w * 0.008, dh, at_night(C.mixc(s.paper, s.muted, 0.12), lit))
    look.block(ctx, lambda: C.rrect(ctx, x - dw * 0.8, door[1] - w * 0.045, dw * 1.6, w * 0.03, w * 0.008), C.mixc(wc, s.ink, 0.35), shadow=False)
    C.rect(ctx, x0, y - w * 0.03, w, w * 0.03, C.mixc(wc, s.ink, 0.28))
    C.rect(ctx, door[0] - w * 0.02, y - w * 0.02, dw + w * 0.04, w * 0.02, at_night(C.mixc(s.paper, s.muted, 0.4), lit))
    return {'door': door, 'step': (x, y), 'windows': wins, 'roof': y - h, 'wall': (x0, y - h, w, h)}


def tower(ctx, x, y, w, h, col='primary', lit=0.0, frac=0.5, seed=2, t=0.0, mast=True, shadow=True):
    """A glass office tower on the ground at (x, y), w wide and h tall: a curtain wall of panes between thin mullions,
    a lobby with a revolving-door bay, a crown, a mast with a slow red beacon. lit 0..1 is the night; frac the share of
    lit panes (by seed). Returns anchors: lobby (box), step, sign (a blank band over the lobby), roof (y), beacon."""
    s = look.S()
    bc = at_night(C.mixc(s.col(col), s.ink, 0.25), lit)
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.6, w * 0.04, 0.22)
    x0 = x - w / 2
    beacon = (x, y - h - w * 0.42)
    if mast:
        C.line(ctx, [(x, y - h), (beacon[0], beacon[1] + w * 0.02)], C.mixc(s.ink, s.muted, 0.35), w * 0.02)
        on = 0.5 + 0.5 * math.sin(t * 2.2)
        C.circle(ctx, *beacon, w * 0.028, C.mixc(C.mixc(_tone('alarm'), s.ink, 0.5), _tone('alarm'), on))
        _glow(ctx, *beacon, w * 0.16, _tone('alarm'), 0.5 * on * (0.3 + 0.7 * lit))
    C.rect(ctx, x0 + w * 0.12, y - h - w * 0.08, w * 0.76, w * 0.1, C.mixc(bc, s.ink, 0.25), w * 0.01)      # the crown
    look.block(ctx, lambda: C.rrect(ctx, x0, y - h, w, h, w * 0.015), bc, shadow=False)
    lob = w * 0.34
    n = max(3, int(round(w / (h / 14))))
    rows = max(4, int((h - lob) / (w / n * 1.25)))
    pw, ph_ = (w * 0.9) / n, (h - lob - w * 0.06) / rows
    day = at_night(C.mixc(_tone('sky'), bc, 0.35), lit, 0.6)
    for r in range(rows):
        for c in range(n):
            i = r * n + c
            k = C.clamp(lit) * _on(seed, i, frac) * (0.9 + 0.1 * C.wob(t, 0.19, i))
            shade = 0.06 * C.noise1(i * 1.7, seed + 9)
            C.rect(ctx, x0 + w * 0.05 + pw * c + pw * 0.06, y - h + w * 0.04 + ph_ * r + ph_ * 0.08, pw * 0.88, ph_ * 0.84,
                   C.mixc(C.shade(day, shade), _warm(), k), pw * 0.04)
    with C.clip(ctx, lambda: ctx.rectangle(x0, y - h, w, h - lob)):                                        # the sky on the glass
        C.poly(ctx, [(x0 + w * 0.05, y - lob), (x0 + w * 0.6, y - h), (x0 + w * 0.9, y - h), (x0 + w * 0.35, y - lob)])
        C.fill(ctx, C.alpha(s.paper, 0.1 * (1 - C.clamp(lit))))
    sign = (x0 + w * 0.1, y - lob + w * 0.015, w * 0.8, w * 0.08)
    C.rect(ctx, *sign, C.mixc(bc, s.ink, 0.35), w * 0.01)
    lobby = (x0 + w * 0.14, y - lob + w * 0.12, w * 0.72, lob - w * 0.12)
    C.rect(ctx, *lobby, C.mixc(C.mixc(_tone('sky'), s.ink, 0.35), _warm(), 0.85 * C.clamp(lit)), w * 0.01)
    for q in (0.33, 0.67):
        C.rect(ctx, lobby[0] + lobby[2] * q - w * 0.006, lobby[1], w * 0.012, lobby[3], bc)
    C.rect(ctx, x0, y - w * 0.025, w, w * 0.025, C.mixc(bc, s.ink, 0.35))
    return {'lobby': lobby, 'step': (x, y), 'sign': sign, 'roof': y - h, 'beacon': beacon}


def skyline(ctx, x0, x1, base, h, seed=1, col=None, lit=0.0, frac=0.35, t=0.0, gap=0.0):
    """A row of far buildings from x0 to x1 standing on `base`, up to h tall: plain silhouettes of mixed widths and
    heights with flat, stepped and pitched tops, a few antennas, and small windows that come on with lit (0..1). Draw
    two or three rows with different seeds, colours and heights (inside depth layers) for a city with depth."""
    s = look.S()
    col = C.mixc(_tone('sky'), s.ink, 0.45) if col is None else s.col(col)
    r = C.rnd(seed)
    x = x0 - 40
    i = 0
    with C.bleed():
        while x < x1 + 40:
            bw = h * r.uniform(0.22, 0.5)
            bh = h * r.uniform(0.35, 1.0)
            kind = r.choice(('flat', 'flat', 'step', 'pitch', 'mast'))
            C.rect(ctx, x, base - bh, bw + 1, bh + 2, col)
            if kind == 'step':
                C.rect(ctx, x + bw * 0.2, base - bh - h * 0.07, bw * 0.6, h * 0.08, col)
            elif kind == 'pitch':
                C.poly(ctx, [(x, base - bh + 1), (x + bw / 2, base - bh - h * 0.1), (x + bw + 1, base - bh + 1)]); C.fill(ctx, col)
            elif kind == 'mast':
                C.line(ctx, [(x + bw * 0.5, base - bh), (x + bw * 0.5, base - bh - h * 0.16)], col, max(2.0, h * 0.012))
            if lit > 0.01:
                cw = max(8.0, h * 0.045)
                nc, nr = int(bw / (cw * 1.7)), int(bh / (cw * 1.9))
                for a in range(nr):
                    for b in range(nc):
                        j = i * 97 + a * 13 + b
                        if _on(seed, j, frac):
                            k = lit * (0.85 + 0.15 * C.wob(t, 0.17, j))
                            C.rect(ctx, x + cw * 0.5 + b * cw * 1.7, base - bh + cw * 0.7 + a * cw * 1.9, cw * 0.8, cw, C.alpha(_warm(), 0.85 * k))
            x += bw + gap * h * r.uniform(0.0, 1.0)
            i += 1


def tree(ctx, x, y, h, kind='round', col='secondary', t=0.0, seed=0, shadow=True, lit=0.0, wind=1.0):
    """A tree on the ground at (x, y), h tall, swaying slowly from its base. kind: 'round' (a street tree), 'pine',
    'palm' (a tall bare trunk with fronds), 'bush' (no trunk). lit 0..1 is the night: the leaves go dark. wind
    (1 calm .. 3 a gale) widens the sway and gusts through it; change it as freely as you like, the clock stays t."""
    s = look.S()
    leaf = at_night(col, lit)
    trunk = at_night(_tone('wood'), lit)
    sway = 0.02 * C.wob(t, 0.16, seed) * (0.6 + 0.4 * wind) + 0.011 * max(0.0, wind - 1) * (C.wob(t, 0.41, seed + 3) - 0.6)
    if shadow:
        C.soft_shadow(ctx, x, y, h * 0.28, h * 0.025, 0.2)
    with C.at(ctx, x, y, rot=sway):
        if kind == 'bush':
            for dx, dy, r in ((-0.5, -0.32, 0.36), (0.45, -0.3, 0.34), (0, -0.5, 0.5)):
                look.block(ctx, lambda dx=dx, dy=dy, r=r: ctx.arc(dx * h, dy * h, r * h, 0, C.TAU), C.mixc(leaf, s.ink, 0.1 if dx else 0.0), shadow=False)
            return
        if kind == 'palm':
            ctx.new_path(); ctx.move_to(-h * 0.035, 0); ctx.curve_to(-h * 0.02, -h * 0.4, h * 0.03, -h * 0.6, h * 0.05, -h * 0.84)
            ctx.line_to(h * 0.095, -h * 0.84); ctx.curve_to(h * 0.08, -h * 0.6, h * 0.035, -h * 0.4, h * 0.04, 0); ctx.close_path()
            C.fill(ctx, trunk)
            bx, by = h * 0.07, -h * 0.84
            for i in range(6):
                a = -math.pi / 2 + (i - 2.5) * 0.52 + 0.05 * C.wob(t, 0.3, i + seed)
                dx, dy = h * 0.36 * math.cos(a), h * 0.2 * math.sin(a) + h * 0.2 * abs(math.cos(a)) ** 1.6
                ctx.new_path(); ctx.move_to(bx, by)
                ctx.curve_to(bx + dx * 0.3, by + dy * 0.3 - h * 0.16, bx + dx * 0.75, by + dy * 0.6 - h * 0.14, bx + dx, by + dy)
                ctx.curve_to(bx + dx * 0.75, by + dy * 0.6 - h * 0.05, bx + dx * 0.3, by + dy * 0.3 - h * 0.04, bx, by)
                ctx.close_path(); C.fill(ctx, C.mixc(leaf, s.ink, 0.07 * (i % 3)))
            C.circle(ctx, h * 0.07, -h * 0.84, h * 0.035, C.mixc(trunk, s.ink, 0.2))
            return
        C.rect(ctx, -h * 0.035, -h * 0.62, h * 0.07, h * 0.62, trunk, h * 0.01)      # well up into the crown, so no sky shows between them
        if kind == 'pine':
            for i in range(3):
                yy = -h * (0.22 + 0.24 * i)
                wv = h * (0.3 - 0.07 * i)
                look.block(ctx, lambda yy=yy, wv=wv: _rpoly(ctx, [(-wv, yy), (0, yy - h * 0.34), (wv, yy)], h * 0.02), C.mixc(leaf, s.ink, 0.12 * (2 - i) / 2), shadow=False)
        else:
            for dx, dy, r, d in ((-0.16, -0.58, 0.2, 0.1), (0.16, -0.6, 0.2, 0.06), (0, -0.74, 0.26, 0.0)):
                look.block(ctx, lambda dx=dx, dy=dy, r=r: ctx.arc(dx * h, dy * h, r * h, 0, C.TAU), C.mixc(leaf, s.ink, d), shadow=False)
            ctx.new_path(); ctx.arc(0, -h * 0.74, h * 0.2, math.pi * 1.1, math.pi * 1.6)
            C.stroke(ctx, C.alpha(s.paper, 0.18 * (1 - 0.7 * C.clamp(lit))), h * 0.02)


def street_lamp(ctx, x, y, h, lit=0.0, t=0.0, arm=1, shadow=True):
    """A street lamp on the ground at (x, y), h tall, its arm reaching to the right (arm=1) or the left (-1); lit 0..1
    turns the lamp on with a cone of light down to the ground. Returns anchors: lamp (the light's place), pool (the
    middle of the light on the ground)."""
    s = look.S()
    metal = C.mixc(s.ink, s.muted, 0.6)
    if shadow:
        C.soft_shadow(ctx, x, y, h * 0.08, h * 0.012, 0.25)
    lx, ly = x + arm * h * 0.2, y - h * 0.97
    k = C.clamp(lit) * (0.95 + 0.05 * C.wob(t, 0.5))
    if k > 0.01:
        C.poly(ctx, [(lx - h * 0.03, ly), (lx + h * 0.03, ly), (lx + h * 0.24, y), (lx - h * 0.24, y)])
        ctx.set_source(C.lgrad(0, ly, 0, y, [(0, C.alpha(_warm(), 0.42 * k)), (1, C.alpha(_warm(), 0.04 * k))])); ctx.fill()
        ctx.save(); ctx.translate(lx, y); ctx.scale(1, 0.16); ctx.new_path(); ctx.arc(0, 0, h * 0.24, 0, C.TAU); ctx.restore()
        C.fill(ctx, C.alpha(_warm(), 0.22 * k))
    C.rect(ctx, x - h * 0.022, y - h * 0.1, h * 0.044, h * 0.1, metal, h * 0.008)
    C.line(ctx, [(x, y - h * 0.05), (x, y - h * 0.9)], metal, h * 0.02)
    ctx.new_path(); ctx.move_to(x, y - h * 0.9); ctx.curve_to(x, y - h * 1.0, x + arm * h * 0.05, y - h, lx, y - h)
    C.stroke(ctx, metal, h * 0.02)
    look.block(ctx, lambda: C.rrect(ctx, lx - h * 0.055, ly - h * 0.038, h * 0.11, h * 0.035, h * 0.012), metal, shadow=False)
    C.rect(ctx, lx - h * 0.04, ly - h * 0.006, h * 0.08, h * 0.014, C.mixc(C.mixc(s.paper, s.muted, 0.5), _warm(), k), h * 0.006)
    if k > 0.01:
        _glow(ctx, lx, ly, h * 0.16, _warm(), 0.6 * k)
    return {'lamp': (lx, ly), 'pool': (lx, y)}


def traffic_light(ctx, x, y, h, state='red', t=0.0, k=1.0, shadow=True):
    """A traffic light on its pole on the ground at (x, y), h tall. state: 'red', 'amber', 'green', or 'flash' (amber
    blinking with eased edges). k 0..1 fades the lit lamp in, so a change never pops: ease it over 0.2 s in the film.
    Returns anchors: head (box), lamps {'red': (x, y), ...}."""
    s = look.S()
    metal = C.mixc(s.ink, s.muted, 0.3)
    if shadow:
        C.soft_shadow(ctx, x, y, h * 0.07, h * 0.012, 0.25)
    C.rect(ctx, x - h * 0.025, y - h * 0.08, h * 0.05, h * 0.08, metal, h * 0.008)
    C.line(ctx, [(x, y - h * 0.04), (x, y - h * 0.62)], metal, h * 0.022)
    head = (x - h * 0.075, y - h, h * 0.15, h * 0.4)
    look.block(ctx, lambda: C.rrect(ctx, *head, h * 0.03), C.mixc(s.ink, s.muted, 0.12), shadow=False)
    cols = {'red': _tone('alarm'), 'amber': s.accent, 'green': _tone('ok')}
    lamps = {}
    for i, name in enumerate(('red', 'amber', 'green')):
        cy = head[1] + head[3] * (0.19 + 0.31 * i)
        on = k if state == name else 0.0
        if state == 'flash' and name == 'amber':
            on = k * C.smooth(0.5 + 0.5 * math.sin(t * 5.0))
        C.circle(ctx, x, cy, h * 0.047, C.mixc(C.mixc(cols[name], s.ink, 0.72), cols[name], on))
        ctx.new_path(); ctx.arc(x, cy, h * 0.052, math.pi, C.TAU); C.stroke(ctx, C.mixc(s.ink, s.muted, 0.3), h * 0.012)   # the visor
        if on > 0.01:
            _glow(ctx, x, cy, h * 0.14, cols[name], 0.55 * on)
        lamps[name] = (x, cy)
    return {'head': head, 'lamps': lamps}


def road_sign(ctx, x, y, h, shape='round', fill='paper', rim='primary', size=None, shadow=True):
    """A road sign on a post on the ground at (x, y), h tall, with a blank face for the film's symbol or word. shape:
    'round' (a rule), 'tri' (a warning), 'diamond', 'board' (a wide direction board), 'stop' (an octagon). It stands
    beside a road, never on it (docs/RULES.md, Places). Returns anchors: face (a box inside the sign), centre."""
    s = look.S()
    metal = C.mixc(s.ink, s.muted, 0.4)
    r = size or h * 0.2
    if shadow:
        C.soft_shadow(ctx, x, y, h * 0.07, h * 0.012, 0.25)
    cy = y - h + r
    C.line(ctx, [(x, y), (x, cy)], metal, h * 0.022)
    rc, fc = s.col(rim), s.col(fill)

    def path(k):
        if shape == 'tri':
            _rpoly(ctx, [(x - r * 1.05 * k, cy + r * 0.75 * k + r * 0.12 * (1 - k)), (x, cy - r * 1.0 * k + r * 0.12 * (1 - k) * 0), (x + r * 1.05 * k, cy + r * 0.75 * k + r * 0.12 * (1 - k))], r * 0.12)
        elif shape == 'diamond':
            _rpoly(ctx, [(x - r * k, cy), (x, cy - r * k), (x + r * k, cy), (x, cy + r * k)], r * 0.1)
        elif shape == 'board':
            C.rrect(ctx, x - r * 1.7 * k - r * 0.1 * (1 - k) * 0, cy - r * 0.7 * k, r * 3.4 * k, r * 1.4 * k, r * 0.12)
        elif shape == 'stop':
            C.poly(ctx, [(x + r * k * math.cos(math.pi / 8 + i * math.pi / 4), cy + r * k * math.sin(math.pi / 8 + i * math.pi / 4)) for i in range(8)])
        else:
            ctx.arc(x, cy, r * k, 0, C.TAU)
    look.block(ctx, lambda: path(1.0), rc, shadow=False)
    if shape == 'tri':
        ctx.new_path(); _rpoly(ctx, [(x - r * 0.74, cy + r * 0.58), (x, cy - r * 0.68), (x + r * 0.74, cy + r * 0.58)], r * 0.06); C.fill(ctx, fc)
        face = (x - r * 0.36, cy - r * 0.08, r * 0.72, r * 0.6)
    elif shape == 'board':
        ctx.new_path(); C.rrect(ctx, x - r * 1.58, cy - r * 0.58, r * 3.16, r * 1.16, r * 0.08); C.fill(ctx, fc)
        face = (x - r * 1.45, cy - r * 0.45, r * 2.9, r * 0.9)
    elif shape == 'stop':
        face = (x - r * 0.68, cy - r * 0.3, r * 1.36, r * 0.6)
    else:
        ctx.new_path(); path(0.8); C.fill(ctx, fc)
        k = 0.52 if shape == 'round' else 0.38
        face = (x - r * k, cy - r * k, 2 * r * k, 2 * r * k)
    return {'face': face, 'centre': (x, cy)}


def bus_stop(ctx, x, y, h, col='primary', lit=0.0, t=0.0, shadow=True):
    """A bus shelter on the ground at (x, y), h tall (make it a person's height times 1.35): a roof on two posts, a
    glass back, a bench, a blank poster panel at one end and a blank stop flag on a pole. Returns anchors: poster
    (box), flag (box), seat (where someone sits: x, y of the bench top), wait (where someone stands)."""
    s = look.S()
    metal = C.mixc(s.ink, s.muted, 0.35)
    w = h * 1.5
    x0 = x - w / 2
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.6, h * 0.03, 0.22)
    C.rect(ctx, x0 + w * 0.04, y - h * 0.88, w * 0.72, h * 0.8, C.alpha(C.mixc(_tone('sky'), s.paper, 0.5), 0.35 - 0.2 * C.clamp(lit)), h * 0.01)   # the glass back
    for q in (0.04, 0.4, 0.76):
        C.line(ctx, [(x0 + w * q, y), (x0 + w * q, y - h * 0.95)], metal, h * 0.022)
    poster = (x0 + w * 0.79, y - h * 0.84, w * 0.19, h * 0.66)
    C.line(ctx, [(poster[0] + poster[2] / 2, y), (poster[0] + poster[2] / 2, poster[1] + poster[3])], metal, h * 0.022)
    look.block(ctx, lambda: C.rrect(ctx, poster[0] - h * 0.015, poster[1] - h * 0.015, poster[2] + h * 0.03, poster[3] + h * 0.03, h * 0.012), metal, shadow=False)
    C.rect(ctx, *poster, C.mixc(s.paper, _warm(), 0.5 * C.clamp(lit)))
    look.block(ctx, lambda: C.rrect(ctx, x0 - w * 0.03, y - h, w * 1.06, h * 0.07, h * 0.02), at_night(col, lit), shadow=False)
    seat = (x0 + w * 0.4, y - h * 0.27)
    look.block(ctx, lambda: C.rrect(ctx, x0 + w * 0.1, seat[1], w * 0.6, h * 0.04, h * 0.012), at_night(_tone('wood'), lit), shadow=False)
    for q in (0.16, 0.64):
        C.line(ctx, [(x0 + w * q, seat[1] + h * 0.04), (x0 + w * q, y)], metal, h * 0.018)
    fx = x0 - w * 0.16
    C.line(ctx, [(fx, y), (fx, y - h * 1.12)], metal, h * 0.02)
    flag = (fx - h * 0.09, y - h * 1.22, h * 0.18, h * 0.18)
    look.block(ctx, lambda: C.rrect(ctx, *flag, h * 0.025), at_night(col, lit, 0.3), shadow=False)
    return {'poster': poster, 'flag': (flag[0] + h * 0.02, flag[1] + h * 0.02, h * 0.14, h * 0.14), 'seat': seat, 'wait': (x0 - w * 0.02, y)}


def bench(ctx, x, y, w, col=None, shadow=True, lit=0.0):
    """A park bench on the ground at (x, y), w wide: slatted seat and back on two iron legs (lit 0..1: darker by night). Returns anchors: seat
    (x, y of the seat's top, where hips go), back (y of the back's top)."""
    s = look.S()
    wood = at_night(_tone('wood') if col is None else col, lit)
    metal = C.mixc(s.ink, s.muted, 0.35)
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.6, w * 0.04, 0.22)
    sy = y - w * 0.26
    for q in (-0.38, 0.38):
        C.line(ctx, [(x + q * w, y), (x + q * w, sy - w * 0.26)], metal, w * 0.03)
        C.line(ctx, [(x + q * w - w * 0.05, y), (x + q * w + w * 0.05, y)], metal, w * 0.03)
    for i in range(3):
        look.block(ctx, lambda i=i: C.rrect(ctx, x - w / 2, sy - w * 0.28 + i * w * 0.075, w, w * 0.055, w * 0.012), C.mixc(wood, s.ink, 0.06 * i), shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2 - w * 0.01, sy, w * 1.02, w * 0.06, w * 0.014), wood, shadow=False)
    return {'seat': (x, sy), 'back': sy - w * 0.28}


def fence(ctx, x0, x1, y, h, col='paper', kind='picket', gap=None, lit=0.0):
    """A fence along the ground from x0 to x1 at y, h tall. kind: 'picket' (pointed boards on two rails), 'rail' (posts
    and two rails), 'wall' (a low wall with a coping). lit 0..1: darker by night."""
    s = look.S()
    fc = at_night(col, lit)
    if kind == 'wall':
        look.block(ctx, lambda: ctx.rectangle(x0, y - h, x1 - x0, h), fc, shadow=False)
        C.rect(ctx, x0 - h * 0.04, y - h - h * 0.08, x1 - x0 + h * 0.08, h * 0.12, C.mixc(fc, s.ink, 0.25), h * 0.03)
        C.rect(ctx, x0, y - h * 0.1, x1 - x0, h * 0.1, C.mixc(fc, s.ink, 0.2))
        return
    step = gap or (h * 0.34 if kind == 'picket' else h * 1.6)
    n = max(1, int(round((x1 - x0) / step)))
    step = (x1 - x0) / n
    rail = C.mixc(fc, s.ink, 0.18)
    for q in (0.3, 0.72):
        C.rect(ctx, x0, y - h * q - h * 0.04, x1 - x0, h * 0.08, rail)
    for i in range(n + 1):
        px = x0 + i * step
        if kind == 'picket':
            bw = step * 0.56
            look.block(ctx, lambda px=px, bw=bw: C.poly(ctx, [(px - bw / 2, y), (px - bw / 2, y - h * 0.86), (px, y - h), (px + bw / 2, y - h * 0.86), (px + bw / 2, y)]), fc, shadow=False)
        else:
            look.block(ctx, lambda px=px: C.rrect(ctx, px - h * 0.06, y - h, h * 0.12, h, h * 0.03), fc, shadow=False)


def road(ctx, y, h, scroll=0.0, kerb=True, dashes=True, x0=None, x1=None, crossing=None):
    """A road seen from the side: asphalt from y down h pixels, a kerb along its top edge, centre dashes that move
    left as scroll (the distance travelled, in pixels) grows. crossing: the x of a zebra crossing's middle, or None.
    Vehicles stand on `lane` (returned), people on `kerb`. Returns anchors: kerb (y), lane (y), far (y)."""
    s = look.S()
    x0 = -80 if x0 is None else x0
    x1 = C.W + 80 if x1 is None else x1
    asphalt = C.mixc(_tone('floor'), s.ink, 0.55)
    with C.bleed():
        C.rect(ctx, x0, y, x1 - x0, h, asphalt)
        if dashes:
            dl, dg = h * 0.5, h * 0.42
            off = -(scroll % (dl + dg))
            xx = x0 + off
            while xx < x1:
                C.rect(ctx, xx, y + h * 0.5 - h * 0.025, dl, h * 0.05, C.alpha(s.paper, 0.75), h * 0.01)
                xx += dl + dg
        if crossing is not None:
            C.rect(ctx, crossing - h * 0.62, y + h * 0.04, h * 1.24, h * 0.92, asphalt)
            for i in range(6):
                C.rect(ctx, crossing - h * 0.6 + i * h * 0.21, y + h * 0.08, h * 0.12, h * 0.84, C.alpha(s.paper, 0.85), h * 0.01)
        if kerb:
            C.rect(ctx, x0, y - h * 0.07, x1 - x0, h * 0.1, C.mixc(_tone('floor'), s.paper, 0.35))
            C.rect(ctx, x0, y + h * 0.02, x1 - x0, h * 0.025, C.alpha(s.ink, 0.25))
    return {'kerb': y - h * 0.07, 'lane': y + h * 0.42, 'far': y + h * 0.3}


# ---------- the review sheet ----------
def _sheet_film(brand=None):
    import os, types
    from . import style
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    style.load(brand or os.path.join(root, 'examples', 'blank', 'brand.json'))
    W, H = C.W, C.H
    gy = H * 0.8

    def ground(ctx, n):
        s = look.S()
        with C.bleed():
            C.rect(ctx, -50, -50, W + 100, H + 100, C.mixc(_tone('sky'), C.mixc(_tone('night'), s.ink, 0.3), n))
            C.rect(ctx, -50, gy, W + 100, H - gy + 50, C.mixc(_tone('floor'), s.ink, 0.5 * n))

    from .scenes import standin
    PH = H * 0.3
    ph = H * 0.165

    def homes(n):
        def fn(ctx, t):
            ground(ctx, n)
            a = house(ctx, W * 0.2, gy, W * 0.3, lit=n, t=t)
            standin(ctx, *a['visitor'], ph, 'stand')
            house(ctx, W * 0.52, gy, W * 0.24, col='soft', roof='secondary', door='primary', lit=n, flip=True, door_open=1.0, t=t)
            b = shop(ctx, W * 0.82, gy, W * 0.3, person_h=ph, lit=n, t=t)
            standin(ctx, *b['customer'], ph, 'stand')
        fn.__name__ = f'house, house (flip, door open), shop{" at night" if n else ""}'
        return fn

    def city(n):
        def fn(ctx, t):
            ground(ctx, n)
            s = look.S()
            skyline(ctx, 0, W, gy, H * 0.5, seed=4, col=C.mixc(_tone('sky'), s.ink, 0.25 + 0.3 * n), lit=n, t=t)
            apartment(ctx, W * 0.2, gy, W * 0.26, H * 0.62, lit=n, t=t)
            tower(ctx, W * 0.5, gy, W * 0.16, H * 0.66, lit=n, t=t)
            apartment(ctx, W * 0.8, gy, W * 0.3, H * 0.42, col='accent', floors=3, cols=5, lit=n, seed=5, t=t)
        fn.__name__ = f'skyline, apartment, tower{" at night" if n else ""}'
        return fn

    def street(n):
        def fn(ctx, t):
            ground(ctx, n)
            ry = gy + H * 0.04
            road(ctx, ry, H * 0.14, scroll=t * 200, crossing=W * 0.5)
            tree(ctx, W * 0.08, gy, PH * 1.5, 'round', t=t, lit=n)
            tree(ctx, W * 0.17, gy, PH * 1.7, 'pine', t=t, seed=2, lit=n)
            tree(ctx, W * 0.27, gy, PH * 2.0, 'palm', t=t, seed=3, lit=n)
            tree(ctx, W * 0.36, gy, PH * 0.4, 'bush', t=t, seed=4, lit=n)
            street_lamp(ctx, W * 0.43, gy, PH * 2.0, lit=n, t=t)
            traffic_light(ctx, W * 0.58, gy, PH * 1.5, 'green' if not n else 'red', t=t)
            for i, sh in enumerate(('round', 'tri', 'diamond', 'stop', 'board')):
                road_sign(ctx, W * (0.645 + 0.072 * i + (0.005 if sh == 'board' else 0)), gy, PH * (1.2 if sh != 'board' else 1.75), sh, size=PH * 0.16, rim=('primary', 'accent', 'accent', 'primary', 'secondary')[i], fill=('paper', 'paper', 'accent', 'primary', 'secondary')[i])
            standin(ctx, W * 0.52, gy, PH, 'stand')
        fn.__name__ = f'road, trees, lamp, lights, signs{" at night" if n else ""}'
        return fn

    def furniture(ctx, t):
        ground(ctx, 0)
        a = bus_stop(ctx, W * 0.32, gy, PH * 1.35, t=t)
        standin(ctx, *a['wait'], PH, 'stand')
        bench(ctx, W * 0.57, gy, PH * 0.9)
        fence(ctx, W * 0.67, W * 0.78, gy, PH * 0.5)
        fence(ctx, W * 0.8, W * 0.89, gy, PH * 0.45, kind='rail', col='soft')
        fence(ctx, W * 0.91, W * 0.99, gy, PH * 0.4, kind='wall', col='soft')
    furniture.__name__ = 'bus stop, bench, fences (wall, picket, rail)'
    shots = [homes(0), homes(1), city(0), city(1), street(0), street(1), furniture]
    return types.SimpleNamespace(DUR=float(len(shots)), SHOTS=[(float(i), float(i + 1), fn) for i, fn in enumerate(shots)], _dir=root)


def sheet(path, brand=None, cols=2, tw=1200):
    """a contact sheet of every building and street piece, day and night, in the given brand (default: examples/blank)"""
    from . import render
    m = _sheet_film(brand)
    render._film = m
    return render.sheet(m, path, cols=cols, tw=tw)


if __name__ == '__main__':
    import argparse, sys
    ap = argparse.ArgumentParser(description='buildings and street furniture in the film\'s look')
    ap.add_argument('--sheet', required=True, help='write a contact sheet of every piece')
    ap.add_argument('--brand', help='brand.json to draw them in (default: examples/blank)')
    a = ap.parse_args()
    print(sheet(a.sheet, a.brand))
    sys.exit(0)
