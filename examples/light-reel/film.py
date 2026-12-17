"""LIGHT REEL: one day of light, from the sun coming up to the last lamp, with one person in it. A demo and review
film of motionkit/light.py: every shot names the functions at work.

    python -m motionkit.storyboard examples/light-reel/storyboard.csv --film examples/light-reel/film.py
    python -m motionkit.render examples/light-reel/film.py --check
    python -m motionkit.pace examples/light-reel/film.py
    python -m motionkit.render examples/light-reel/film.py --sheet out/light-reel/sheet.png
    python -m motionkit.preview examples/light-reel/film.py --out out/light-reel

The story, in clock order: dawn over her house (she steps out and shades her eyes at the sun); morning (she draws
the curtains and the sun's patch pours across the floor); noon in the garden (a cloud crosses the sun and every
shadow fades and comes back at once); the sun's rim round her in a close-up; the afternoon woods (she steps into a
shaft); sunset on a rooftop (her hand covers the sun and the flare dies; the sun sinks behind a tower); night (her
hand on the switch, a pendant that dies in flickers, the floor lamp she turns on); and the title, LIGHT, as the next
day's sun comes up behind it. The sun is the running object: each outdoor shot takes it where the last one left it.

Every shot has ONE light as data (a `light.Light`, or the `light.day` of one number), and everything it does in that
shot is worked out from it: move the light and the shadows, the rim, the shafts, the flare and the window's patch
follow. The shot's heading and the names of the functions are drawn in `overlay`, above the seams, and fade out
before each seam and in after it.
"""
import copy, math, os, sys
import cairo
from contextlib import contextmanager
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, music, fx, vfx, depth, light
from motionkit import buildings as B, props as P, figure as F
from motionkit import transitions as tr
from motionkit.timing import Track

S = style.load('brand.json')
BPM = 100
BEAT = 60 / BPM                             # 0.6 s
BAR = 4 * BEAT                              # 2.4 s
BED = dict(mood='dreamy', bpm=BPM, seed=4)  # a light, low bed made in code (docs/RULES.md, Music beds)
SHOTS = []
CUES = []
LABELS = []                                 # (t0, t1, heading, names(t)) of every shot, for the overlay
WHO = 'pop-iris'                            # the one person of the film
ST = F.STYLES[WHO]
HU = F.height_of(WHO)                       # her height in head units


def shot(title, t0, t1, names):
    """add the function as the shot from t0 to t1 (seconds); names: the functions at work, a list or a function of t"""
    def put(fn):
        def run(ctx, t, fn=fn, t0=t0):
            fn(ctx, t, t - t0)
        run.__doc__, run.__name__ = fn.__doc__, fn.__name__      # the contact sheet names each cell by it
        SHOTS.append((t0, t1, run))
        LABELS.append((t0, t1, title, names))
        return fn
    return put


@contextmanager
def view(ctx, z, wx, wy, sx=None, sy=None):
    """the shot's camera: the world point (wx, wy) seen at the screen point (sx, sy) (default the middle), z times
    closer than the plain picture"""
    ctx.save()
    ctx.translate(C.W / 2 if sx is None else sx, C.H / 2 if sy is None else sy)
    ctx.scale(z, z)
    ctx.translate(-wx, -wy)
    try:
        yield
    finally:
        ctx.restore()


def px_of(h):
    """px per head unit for her drawn h px tall"""
    return h / HU


def her(ctx, x, y, h, p, yaw=90.0, expr='neutral', t=0.0, look_at=None, box_up=1.25, out=None):
    """capture her (a cutout), standing on (x, y), h px tall, in pose p; draw it later with light.lit or paint().
    out: a dict that gets her solved rig as 'rig' (to find a hand on the screen)"""
    def draw():
        r = F.person(ctx, x, y, h, WHO, p, yaw=yaw, expr=expr, t=t, seed=3, look_at=look_at)
        if out is not None:
            out['rig'] = r
    return light.cutout(ctx, draw, light.box(x, y, h, h * 1.1, up=box_up))


def shading(p, u, nm='R'):
    """pose p with hand nm brought up flat to the brow, as when looking into the sun (u = 0..1, eased by the caller)"""
    if u <= 0.001:
        return p
    q = copy.deepcopy(p)
    r = F.Rig(ST, q, 1.0)
    hc = r.J['headC']
    B_ = ST['build']
    sd = 1 if nm == 'R' else -1
    tgt = (hc[0] + B_['headRx'] * 1.35, sd * 0.18 * B_['headRx'], hc[2] - 0.42 * B_['headRy'])
    up = copy.deepcopy(q)
    F.arm_to(ST, up, nm, tgt, pole=(0.1, 1.0, 0.25))
    up['arm' + nm]['pron'] = 80
    a0, a1 = q['arm' + nm], up['arm' + nm]
    q['arm' + nm] = {kk: a0.get(kk, 0.0) + (a1[kk] - a0.get(kk, 0.0)) * u for kk in a1}
    q['hand' + nm] = F.hand_shape((p.get('hand' + nm), 'flat', C.clamp(u * 1.5)))
    return q


def ground(ctx, y, col, far=None, hills=((180, 300), (640, 380), (1180, 330), (1660, 400))):
    """the land from y down, wider than the screen (a camera move never shows its edge), with far hills on it"""
    with C.bleed():
        if far is not None:
            for x, r in hills:
                ctx.save(); ctx.translate(x, y + 20); ctx.scale(1, 0.34)
                ctx.new_path(); ctx.arc(0, 0, r, 0, C.TAU); ctx.restore()
                C.fill(ctx, far)
        C.rect(ctx, -900, y, C.W + 1800, C.H - y + 900, S.col(col))


def sun_disc(ctx, L, halo=4.0, a=0.55):
    """the light itself, drawn: its halo and its disc"""
    light.glow(ctx, L, L.r * halo, a)
    with C.bleed():
        C.circle(ctx, L.x, L.y, L.r, C.alpha(C.mixc(light._col(L.col), S.paper, 0.55), min(1.0, L.k * 1.5)))


def ramp(t, t0, t1, fn=C.smooth):
    """0 before t0, 1 after t1, eased between"""
    return fn(C.clamp((t - t0) / max(1e-6, t1 - t0)))


BALL = (660, 985, 36)                       # the garden's ball and pot, in the dawn and the noon shots
POT = (1010, 900, 170)


def garden_things(ctx, t):
    """the ball on the lawn and the pot by the path, as cutouts (drawn later with light.lit)"""
    bx, by, br = BALL
    ball = light.cutout(ctx, lambda: C.circle(ctx, bx, by, br, S.col('primary')), (bx - br - 14, by - br - 14, 2 * br + 28, 2 * br + 28))
    px_, py_, ph = POT
    pot = light.cutout(ctx, lambda: P.plant(ctx, px_, py_, ph, kind='barrel', t=t, seed=3, shadow=False), light.box(px_, py_, ph, 140))
    return ball, pot


# ================================================================================================ 1 dawn
T1, E1 = 0.0, 2 * BAR
GY1, HZ1 = 840, 690                         # the garden's ground line (the house stands on it) and the horizon
HOUSE = (1380, 840)
H1 = 250                                    # her height in the wide


def k_dawn(t):
    """the hour of the dawn shot: the sun comes up fast and slows"""
    return 0.236 + 0.064 * C.out_cubic(C.clamp(t / (E1 + 0.3)))


def day1(t):
    """the Day of the dawn shot (and of the noon shot, in the same garden)"""
    return light.day(k_dawn(t), horizon=HZ1, cx=1460, rx=820, ry=900)


@shot('TIME OF DAY', T1, E1, lambda t: [f'light.day({k_dawn(t):.3f})', 'light.sky', 'light.cast', 'light.ambient'])
def dawn(ctx, t, lt):
    """dawn over her house: the sun clears the hill, the lit windows go dark, she steps out and shades her eyes"""
    D = day1(lt)
    L = D.light
    z = 1.0 + 0.1 * C.inout(C.clamp(lt / (E1 + 0.3)))
    lit = 1 - ramp(lt, 1.8, 1.95)                                   # the windows click off on beat 4
    door = ramp(lt, 2.4, 2.95, C.out_cubic)                         # the door swings on beat 5
    light.sky(ctx, D, t)
    with view(ctx, z, 1000, 640):
        ground(ctx, HZ1, 'grass', C.mixc(S.col('grass'), D.bottom, 0.5))
        with C.bleed():                                             # the path from the door down the lawn
            C.poly(ctx, [(1180, GY1), (1300, GY1), (980, 1300), (640, 1300)]); C.fill(ctx, C.mixc(S.col('earth'), S.col('grass'), 0.35))
        A = {}
        home = light.cutout(ctx, lambda: A.update(B.house(ctx, HOUSE[0], GY1, 820, lit=lit, door_open=door, flip=True, t=t, shadow=False)),
                            (HOUSE[0] - 520, GY1 - 760, 1040, 770))
        tree = light.cutout(ctx, lambda: B.tree(ctx, 170, GY1 + 60, 600, t=t, seed=2, shadow=False), light.box(170, GY1 + 60, 600, 400, up=1.04))
        ball, pot = garden_things(ctx, t)
        dx, dy = A['door'][0] + A['door'][2] / 2, A['door'][1] + A['door'][3]
        # she: in the lit doorway as the door opens, then two steps down the path toward the sun, and the hand up
        walk_u = ramp(lt, 2.95, 3.9, C.inout)
        k = px_of(H1)
        dist = walk_u * 110 / k
        x, y = dx - walk_u * 110, dy + 4 + walk_u * 40
        hh = H1 * (1 + 0.12 * walk_u)                                # nearer the lens as she comes down the path
        stand = F.named('stand', ST, yaw=150)
        p = F.blend(F.walk(ST, dist, yaw=180), stand, ramp(lt, 3.6, 4.0)) if lt > 2.95 else F.named('stand', ST, yaw=90)
        yaw = F.turn_yaw(lt, 2.75, 90, 180, 0.3) if lt < 3.6 else F.turn_yaw(lt, 3.6, 180, 140, 0.4)
        p = shading(p, ramp(lt, 3.95, 4.2, C.out_back))
        gaze = (L.x, L.y) if lt > 3.4 else None
        man = her(ctx, x, y, hh, p, yaw=yaw, expr=F.expr_at([(0, 'neutral'), (4.1, 'happy')], lt), t=t, look_at=gaze)
        for cut, gy in ((home, GY1), (tree, GY1 + 60), (ball, BALL[1] + BALL[2]), (pot, POT[1])):
            light.cast(ctx, L, cut, ground=gy, a=0.3)
        if lt > 2.55:
            light.cast(ctx, L, man, ground=y, a=0.3)
        light.lit(ctx, L, home, shade_a=0, rim_w=5)
        light.lit(ctx, L, tree, shade_a=0.14, rim_w=5)
        light.lit(ctx, L, ball, shadow=0, shade_a=0.3, rim_w=4)
        light.lit(ctx, L, pot, shadow=0, shade_a=0.2, rim_w=4)
        light.ambient(ctx, D)
        if lit > 0.01:                                              # what glows by itself comes after the tint
            for wx, wy, ww, wh in A['windows']:
                C.rect(ctx, wx + 4, wy + 4, ww - 8, wh - 8, C.alpha(S.col('lamp'), 0.85 * lit), 6)
                light.glow(ctx, light.Light(wx + ww / 2, wy + wh / 2, 'lamp', lit), 120, 0.35)
        if lt > 2.55:
            if lt < 3.1:                                            # in the doorway: the frame hides her sides
                with C.clip(ctx, lambda: ctx.rectangle(*A['door'])):
                    light.lit(ctx, L, man, shade_a=0.16, rim_w=5)
            else:
                light.lit(ctx, L, man, shade_a=0.16, rim_w=5)
    return D


CUES += [(T1 + BEAT * 0, 'riser'), (T1 + BEAT * 3, 'tick'), (T1 + BEAT * 4, 'whoosh'), (T1 + 4.2, 'pop')]


def to_screen(z, wx, wy, x, y, sx=None, sy=None):
    """where the world point (x, y) lands on the screen under view(ctx, z, wx, wy, sx, sy)"""
    return ((C.W / 2 if sx is None else sx) + z * (x - wx), (C.H / 2 if sy is None else sy) + z * (y - wy))


def arms_to(p, targets, u, pole=(0.3, 1.0, 0.3)):
    """pose p with each hand nm in targets brought to its body-frame point (f, s, y; hu), u = 0..1 of the way"""
    if u <= 0.001:
        return p
    q = copy.deepcopy(p)
    up = copy.deepcopy(q)
    for nm, tgt in targets.items():
        F.arm_to(ST, up, nm, tgt, pole=pole)
        a0, a1 = q['arm' + nm], up['arm' + nm]
        q['arm' + nm] = {kk: a0.get(kk, 0.0) + (a1[kk] - a0.get(kk, 0.0)) * u for kk in a1}
        q['hand' + nm] = F.hand_shape((p.get('hand' + nm), 'fist', C.clamp(u * 1.5)))
    return q


def room(ctx, fy, wall='wall', floor='floor', skirt=16):
    """a room's back wall down to the floor line fy and the floor in front, wider than the screen"""
    with C.bleed():
        C.rect(ctx, -900, -900, C.W + 1800, C.H + 1800, S.col(wall))
        C.rect(ctx, -900, fy, C.W + 1800, C.H - fy + 900, S.col(floor))
        C.rect(ctx, -900, fy - skirt, C.W + 1800, skirt, C.mixc(S.col(wall), S.ink, 0.18))


# ================================================================================================ 2 morning
T2, E2 = E1, E1 + 2 * BAR
FY2 = 780                                   # the foot of the wall
WIN2 = (520, 150, 420, 450)                 # the window, the morning sun in its upper left pane
H2 = 600
X2, Y2 = 730, FY2 + 70                      # where she stands at the window, her back to us


def day2(lt):
    """the hour of the morning shot: the sun climbs in the window"""
    return light.day(C.mix(0.326, 0.342, C.clamp(lt / (E2 - T2))), horizon=700, cx=1500, rx=1000, ry=800)


def open2(lt):
    """how far the curtains are open: shut, then pulled apart on beat 1"""
    return ramp(lt, 0.45, 1.25, C.inout)


def cam2(lt):
    """the morning camera: a slow push in, drifting right with her"""
    return 1.0 + 0.07 * C.inout(C.clamp(lt / (E2 - T2))), C.mix(860, 960, ramp(lt, 1.8, 4.0, C.inout)), 565


@shot('WINDOW LIGHT', T2, E2, lambda t: ['light.window(opening=gap)', 'light.rim', 'light.cast'])
def morning(ctx, t, lt):
    """morning: she draws the curtains, the sun's patch pours across the floor, she steps into it and stretches"""
    D = day2(lt)
    L = D.light
    op = open2(lt)
    z, wx, wy = cam2(lt)
    with view(ctx, z, wx, wy):
        room(ctx, FY2)
        wx0, wy0, ww, wh = WIN2
        look.block(ctx, lambda: C.rrect(ctx, wx0 - 22, wy0 - 22, ww + 44, wh + 44, 10), 'paper', shadow=False)
        with C.clip(ctx, lambda: light.panes(ctx, WIN2, (2, 2), 16)):
            light.sky(ctx, D, t, stars=0)
        C.rect(ctx, wx0 - 40, wy0 + wh + 22, ww + 80, 18, C.mixc(S.paper, S.muted, 0.2), 6)   # the sill
        P.plant(ctx, 1640, FY2 + 40, 300, t=t, seed=2)
        P.picture(ctx, 1240, 250, 230, 170, kind='hills')
        P.floor_lamp(ctx, LAMP9[0], LAMP9[1], 460, lit=0.0, t=t)
        P.pendant(ctx, PEND9[0], PEND9[1], 300, 130, lit=0.0, t=t)
        # the room is dim until the curtains part
        with C.bleed():
            C.rect(ctx, -900, -900, C.W + 1800, C.H + 1800, C.alpha(C.mixc(S.col('night'), S.ink, 0.3), 0.5 * (1 - op)))
        cur = {}
        drape = lambda: cur.update(P.curtains(ctx, wx0 + ww / 2, wy0 - 34, ww + 150, wh + 110, drawn=1 - op * 0.94, t=t, col='soft'))
        rec = light.cutout(ctx, drape, (wx0 - 120, wy0 - 60, ww + 240, wh + 200))   # measured only: where the gap is
        g0, g1 = cur['gap']
        Lw = L.times(C.smooth(C.clamp((g1 - g0) / 40.0)))
        light.window(ctx, Lw, WIN2, floor=FY2, bars=(2, 2), bar=16, a=0.85, beam=0.16,
                     opening=(g0, wy0 - 40, g1 - g0, wh + 80))
        rec.paint(ctx)
        # she: her hands on the curtains' edges as they part, then she lets go, turns and walks right into the patch
        k = px_of(H2)
        grip = ramp(lt, 0.0, 0.3) * (1 - ramp(lt, 1.35, 1.7))
        hx = lambda gx: (gx - X2) / k                                # her body's right is the screen's right: her back is to us
        hand_y = -(HU * 0.78)
        walk_u = ramp(lt, 1.9, 3.0, C.inout)
        d_px = 290 * walk_u
        x, y = X2 + d_px, Y2 + 40 * walk_u
        if lt < 1.9:
            p = arms_to(F.named('stand', ST), {'L': (0.9, hx(g0 + 10), hand_y), 'R': (0.9, hx(g1 - 10), hand_y)}, grip)
            yaw = F.turn_yaw(lt, 1.55, -90, -10, 0.4)
        elif lt < 3.0:
            p = F.walk(ST, d_px / k, yaw=0)
            yaw = 0
        else:
            su = C.clamp((lt - 3.2) / 2.0)
            p = F.stretch(ST, su * 0.8, yawn=True) if lt > 3.2 else F.named('stand', ST)
            yaw = F.turn_yaw(lt, 3.0, 0, 75, 0.4)
        man = her(ctx, x, y, H2, p, yaw=yaw, expr=p.get('_expr', 'neutral') if isinstance(p, dict) else 'neutral', t=t)
        light.lit(ctx, Lw, man, ground=y, shadow=0.3, shade_a=0.2, rim_w=6)
        light.ambient(ctx, D, 0.4)
    return D


CUES += [(T2 + BEAT * 1, 'whoosh'), (T2 + BEAT * 2, 'ding'), (T2 + BEAT * 5, 'thud'), (T2 + BEAT * 7, 'blip')]


# ================================================================================================ 3 noon
T3, E3 = E2, E2 + 2.25 * BAR                # 5.4 s
H3 = 270


def day3(lt):
    """the hour of the noon shot: the sun high over the same garden"""
    return light.day(C.mix(0.47, 0.49, C.clamp(lt / (E3 - T3))), horizon=HZ1, cx=1060, rx=900, ry=540)


def cloud(ctx, x, y, s, col, path_only=False):
    """a puffy cloud s px across, its middle at (x, y): its path (path_only) or filled in col"""
    ctx.new_path()
    for dx, dy, r in ((-0.32, 0.02, 0.26), (-0.05, -0.12, 0.34), (0.26, -0.02, 0.27), (0.44, 0.08, 0.17), (-0.5, 0.1, 0.16)):
        ctx.new_sub_path(); ctx.arc(x + dx * s, y + dy * s, r * s, 0, C.TAU)
    ctx.new_sub_path(); C.rrect(ctx, x - 0.62 * s, y - 0.02 * s, 1.24 * s, 0.26 * s, 0.13 * s)
    if not path_only:
        C.fill(ctx, col)


def cloud_x(lt, sun_x):
    """the cloud's middle: in from the left, over the sun from beat 5 to beat 8, then on"""
    return sun_x - 330 + 330 * (lt - 5 * BEAT) / (1.5 * BEAT)


@shot('CAST SHADOWS', T3, E3, lambda t: ['light.cast', 'light.covered', 'light.shade'])
def noon(ctx, t, lt):
    """noon: she walks across the garden past a ball and a pot; a cloud crosses the sun and every shadow fades and comes back together"""
    D = day3(lt)
    L = D.light
    light.sky(ctx, D, t)
    cx_ = cloud_x(lt, L.x)
    cy_ = L.y + 10
    cloud(ctx, 1480 + 24 * lt, 210, 230, C.alpha(S.paper, 0.85))           # a far one, slow, never near the sun
    cloud(ctx, cx_, cy_, 330, C.alpha(S.paper, 0.96))
    cover = light.covered(ctx, L, lambda: cloud(ctx, cx_, cy_, 330, None, path_only=True))
    Lc = L.times(1 - 0.92 * cover)
    z, wx, wy = 1.0, C.mix(760, 1040, ramp(lt, 0.0, 4.0, C.inout)), 600
    with view(ctx, z, wx, wy):
        ground(ctx, HZ1, 'grass', C.mixc(S.col('grass'), D.bottom, 0.5))
        with C.bleed():
            C.poly(ctx, [(1180, GY1), (1300, GY1), (980, 1300), (640, 1300)]); C.fill(ctx, C.mixc(S.col('earth'), S.col('grass'), 0.35))
        home = light.cutout(ctx, lambda: B.house(ctx, HOUSE[0], GY1, 820, flip=True, t=t, shadow=False), (HOUSE[0] - 520, GY1 - 760, 1040, 770))
        tree = light.cutout(ctx, lambda: B.tree(ctx, 170, GY1 + 60, 600, t=t, seed=2, shadow=False), light.box(170, GY1 + 60, 600, 400, up=1.04))
        ball, pot = garden_things(ctx, t)
        # she walks in from the left, stops as the light goes and looks up at the cloud, smiles when the sun is back
        go = ramp(lt, 0.1, 3.3, lambda u: u)
        k = px_of(H3)
        d_px = 430 * go
        x, y = 420 + d_px, 905 + 25 * go
        p = F.blend(F.walk(ST, d_px / k, yaw=0), F.named('stand', ST, yaw=40), ramp(lt, 3.1, 3.5))
        yaw = 0 if lt < 3.2 else F.turn_yaw(lt, 3.2, 0, 60, 0.4)
        sun_w = ((L.x - C.W / 2) / z + wx, (L.y - C.H / 2) / z + wy)
        gaze = sun_w if lt > 3.4 else None
        expr = F.expr_at([(0, 'neutral'), (3.4, 'surprised'), (4.9, 'happy')], lt)
        man = her(ctx, x, y, H3, p, yaw=yaw, expr=expr, t=t, look_at=gaze)
        for cut, gy in ((home, GY1), (tree, GY1 + 60), (ball, BALL[1] + BALL[2]), (pot, POT[1]), (man, y)):
            light.cast(ctx, Lc, cut, ground=gy, a=0.34)
        light.lit(ctx, Lc, home, shadow=0, shade_a=0, rim_w=4)
        light.lit(ctx, Lc, tree, shadow=0, shade_a=0.14, rim_w=4)
        light.lit(ctx, Lc, ball, shadow=0, shade_a=0.3, rim_w=4)
        light.lit(ctx, Lc, pot, shadow=0, shade_a=0.2, rim_w=4)
        light.lit(ctx, Lc, man, shadow=0, shade_a=0.18, rim_w=4)
        light.ambient(ctx, D)
        with C.bleed():                                             # the land goes a little grey under the cloud
            C.rect(ctx, -900, HZ1 - 900, C.W + 1800, C.H + 1800, C.alpha(C.mixc(S.col('night'), S.paper, 0.45), 0.16 * cover))
    return D


CUES += [(T3, 'riser'), (T3 + BEAT * 2, 'tick'), (T3 + BEAT * 5, 'whoosh'), (T3 + 3.5, 'blip'), (T3 + BEAT * 8, 'ding')]


# ================================================================================================ 4 squint
T4, E4 = E3, E3 + 3 * BEAT                  # 1.8 s
H4 = 2000                                   # so close that her head and shoulders fill the frame


@shot('RIM AND FORM SHADE', T4, E4, ['light.rim', 'light.shade'])
def squint(ctx, t, lt):
    """close on her face: the sun high behind her; the hand comes up to her brow, the squint turns to a smile, and
    the rim runs round her head and shoulder on the side of the sun"""
    D = day3(E3 - T3 + lt)
    sun = light.Light(1500, 120, D.light.col, D.light.k, r=70, far=True)
    depth.sky(ctx, C.mixc(S.col('sky'), S.paper, 0.15), C.mixc(S.col('sky'), S.col('sun'), 0.5))
    sun_disc(ctx, sun, 6.0, 0.7)
    with C.bleed():                                             # the garden far behind, soft: out of focus
        C.rect(ctx, -60, 930, C.W + 120, 300, C.mixc(S.col('grass'), S.col('sky'), 0.35))
        for i, (bx, by, br) in enumerate(((120, 860, 170), (330, 900, 140), (40, 980, 150))):
            light.glow(ctx, light.Light(bx + 6 * C.wob(t, 0.2, i), by, C.mixc(S.col('secondary'), S.col('sky'), 0.35), 1.0),
                       br * 2.4, 0.9)
    z = 1.0 + 0.06 * C.inout(C.clamp(lt / (E4 - T4)))
    with view(ctx, z, 880, 640):
        p = shading(F.named('stand', ST), ramp(lt, 0.15, 0.6, C.out_back), 'L')
        expr = F.expr_at([(0, 'deadpan'), (1.2, 'happy')], lt)
        man = her(ctx, 860, 330 + H4, H4, p, yaw=70, expr=expr, t=t, look_at=(1400, -300))
        man.paint(ctx)
        light.shade(ctx, sun, man, a=0.22)
        light.rim(ctx, sun, man, w=14)
    return D


CUES += [(T4 + BEAT * 1, 'pop'), (T4 + BEAT * 2, 'blip')]


# ================================================================================================ 5 woods
T5, E5 = E4, E4 + 2 * BAR                   # 4.8 s
TRUNKS = ((150, 70), (470, 96), (760, 64), (1010, 48), (1330, 100), (1640, 72), (1850, 90))
CROWNS = ((40, 30, 140), (240, 80, 125), (420, 0, 120), (585, 95, 100), (715, 20, 110), (850, -50, 80), (1010, -30, 70),
          (1150, -45, 85), (1290, 70, 120), (1470, 10, 115), (1640, 95, 105), (1800, 20, 125), (1940, 90, 100))
TWIGS = ((792, 112, 44), (905, 62, 32), (1085, 66, 38), (1196, 96, 36), (985, 58, 26), (742, 176, 30))   # leaves round the gap
GY5 = 930
H5 = 300


def woods(ctx, t, col):
    """the near trees: trunks from above the frame to the ground, a canopy with a gap; the crowns sway a little, so
    the shafts between them are never still"""
    for x, w in TRUNKS:
        C.poly(ctx, [(x - w * 0.42, -30), (x + w * 0.42, -30), (x + w * 0.6, GY5 - 20), (x - w * 0.6, GY5 - 20)]); C.fill(ctx, col)
    for i, (x, y, r) in enumerate(CROWNS + TWIGS):
        C.circle(ctx, x + 7 * C.wob(t, 0.11, i), y + 4 * C.wob(t, 0.09, i + 40), r, col)


def sun5(lt):
    """the afternoon sun behind the trees: in the leaves, out into the gap on beat 3, drifting on"""
    u = C.inout(C.clamp(lt / (3 * BEAT)))
    return light.Light(C.mix(715, 905, u) + 40 * C.clamp((lt - 3 * BEAT) / (5 * BEAT)), C.mix(60, 128, u), 'sun', 1.0, r=40, far=True)


@shot('GOD RAYS', T5, E5, lambda t: ['light.rays', 'light.occlusion', 'light.covered'])
def woods_walk(ctx, t, lt):
    """the afternoon woods: she walks along the path; the sun slides out from behind the leaves and its shafts open;
    she steps into one and lifts her face to it"""
    L = sun5(lt)
    deep = C.mixc(S.col('night'), S.col('secondary'), 0.3)
    depth.sky(ctx, deep, C.mixc(S.col('secondary'), S.col('sun'), 0.2))
    sun_disc(ctx, L, 7.0, 0.8)
    far = C.mixc(deep, S.col('secondary'), 0.45)
    with C.bleed():
        rn = C.rnd(5)
        for i in range(11):                                     # far trees, pale in the haze
            x, w, h = -60 + i * 200 + rn.uniform(-50, 50), rn.uniform(30, 50), rn.uniform(330, 470)
            C.rect(ctx, x - w / 2, GY5 - 50 - h, w, h + 60, far)
            C.circle(ctx, x, GY5 - 50 - h, w * 2.6, far)
        C.rect(ctx, -60, GY5 - 30, C.W + 120, C.H, C.mixc(deep, S.ink, 0.35))
        C.poly(ctx, [(-60, GY5 + 30), (C.W + 60, GY5 - 10), (C.W + 60, GY5 + 60), (-60, GY5 + 110)])
        C.fill(ctx, C.mixc(S.col('earth'), deep, 0.55))       # the path
    dark = C.mixc(S.ink, S.col('secondary'), 0.16)
    near = lambda: woods(ctx, t, dark)
    with C.bleed():
        near()
    mk = light.occlusion(ctx, near)
    cover = light.covered(ctx, L, mk)
    # she walks in from the left along the path, stops in the shaft and lifts her face to the sun
    go = ramp(lt, 0.0, 3.5, lambda u: u)
    k = px_of(H5)
    d_px = 640 * go
    x, y = 260 + d_px, GY5 + 62 - 40 * go
    p = F.blend(F.walk(ST, d_px / k, yaw=0), F.named('stand', ST, yaw=60), ramp(lt, 3.3, 3.7))
    yaw = 0 if lt < 3.4 else F.turn_yaw(lt, 3.4, 0, 50, 0.45)
    gaze = (L.x, L.y) if lt > 3.6 else None
    expr = F.expr_at([(0, 'neutral'), (3.7, 'enjoy')], lt)
    man = her(ctx, x, y, H5, p, yaw=yaw, expr=expr, t=t, look_at=gaze)
    man.paint(ctx)
    m = light.rays(ctx, L, t, mk, a=0.7, dust=70, seed=3)
    inn = 0.0
    if m is not None:                                           # how much of the shaft's light falls on her chest
        cy_, cx_ = int((y - 0.62 * H5) / light.CELL), int(x / light.CELL)
        hh, ww = m.shape
        inn = float(m[max(0, min(hh - 1, cy_ - 3)):max(0, min(hh, cy_ + 4)), max(0, min(ww - 1, cx_ - 3)):max(0, min(ww, cx_ + 4))].mean())
    Lh = L.times(C.clamp(inn * 4.0) * (1 - cover))
    light.cast(ctx, Lh, man, ground=y, a=0.4)
    light.shade(ctx, L.times(0.6 + 0.4 * (1 - cover)), man, a=0.26)
    light.rim(ctx, Lh, man, w=5)
    return light.day(0.66)


CUES += [(T5 + BEAT * 3, 'ding'), (T5 + BEAT * 6, 'blip'), (T5 + BEAT * 7, 'tick')]


# ================================================================================================ 6 rooftop
T6, E6 = E5, E5 + 2 * BAR                   # 4.8 s
X6, Y6, H6, YAW6 = 1120, 1250, 920, -150    # she stands on the roof, her back three-quarters to us, facing the sun
TOP6 = 960                                  # the top of the parapet: it hides her from the hips down
_SUN6 = {}


def reach6(u):
    """her pose with the left hand out flat toward the sun, u = 0..1 of the way"""
    p = F.named('stand', ST)
    if u <= 0.001:
        return p
    up = copy.deepcopy(p)
    F.arm_to(ST, up, 'L', (2.0, -0.15, -HU * 0.86), pole=(0.0, 1.0, 0.6))
    a0, a1 = p['armL'], up['armL']
    p['armL'] = {kk: a0.get(kk, 0.0) + (a1[kk] - a0.get(kk, 0.0)) * u for kk in a1}
    p['handL'] = F.hand_shape((None, 'flat', C.clamp(u * 1.4)))
    return p


R6 = 26                                     # the sun's disc in this shot


def sun6():
    """where her raised hand is on the screen: the sun is set where the hand hides the most of it"""
    if not _SUN6:
        rs, C.RS = C.RS, 1.0
        ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, C.W, C.H))
        out = {}
        man = her(ctx, X6, Y6, H6, reach6(1.0), yaw=YAW6, t=T6 + 2.5, out=out)
        gx, gy = F.grip(out['rig'], 'L')[:2]
        best = max(((light.covered(ctx, light.Light(gx + dx, gy + dy, r=R6), man), -abs(dx) - abs(dy), gx + dx, gy + dy)
                    for dx in range(-36, 37, 6) for dy in range(-36, 37, 6)))
        C.RS = rs
        _SUN6['xy'] = best[2:]
    return _SUN6['xy']


def day6(lt):
    """the hour of the rooftop: the sun low over the city, sinking"""
    return light.day(C.mix(0.712, 0.722, C.clamp(lt / (E6 - T6))), horizon=700)


def city(ctx, D, t, base, seed_far=9, seed_near=4):
    """the city at dusk: a hazy far row and a darker near row of buildings on `base`"""
    haze = C.mixc(D.bottom, S.col('night'), 0.4)
    near = C.mixc(S.col('night'), D.bottom, 0.18)
    B.skyline(ctx, -200, C.W + 200, base, 300, seed=seed_far, col=haze, gap=0.5)
    B.skyline(ctx, -200, C.W + 200, base + 40, 200, seed=seed_near, col=near, lit=0.3, t=t)


@shot('LENS FLARE', T6, E6, lambda t: ['light.flare', 'light.covered', 'light.rim'])
def rooftop(ctx, t, lt):
    """sunset on a rooftop: the low sun flares in the lens; she raises her hand, covers it and the flare dies; she
    lowers it and the flare blooms back"""
    D = day6(lt)
    sx, sy = sun6()
    L = light.Light(sx, sy + 6 * lt / (E6 - T6), D.light.col, 1.0, r=R6, far=True)
    light.sky(ctx, D, t, discs=False)
    sun_disc(ctx, L, 9.0, 0.75)
    city(ctx, D, t, 700)
    with C.bleed():
        C.rect(ctx, -60, 740, C.W + 120, 400, C.mixc(S.col('night'), D.bottom, 0.1))
    u = ramp(lt, 1.25, 1.8, C.out_back) * (1 - ramp(lt, 3.1, 3.6, C.inout))
    rig = {}
    man = her(ctx, X6, Y6, H6, reach6(u), yaw=YAW6, t=t, out=rig)
    cover = light.covered(ctx, L, man)
    Lb = L.times(1 - cover)
    man.paint(ctx)
    light.shade(ctx, L, man, a=0.3)
    light.rim(ctx, Lb, man, w=9)
    with C.bleed():                                             # the parapet in front of her
        C.rect(ctx, -60, TOP6, C.W + 120, 200, C.mixc(S.col('night'), S.col('dusk'), 0.22))
        C.rect(ctx, -60, TOP6 - 18, C.W + 120, 26, C.mixc(S.col('night'), S.col('dusk'), 0.42), 6)
    light.ambient(ctx, D, 0.5)
    light.flare(ctx, L, cover)
    return D


CUES += [(T6 + BEAT * 3, 'thud'), (T6 + BEAT * 6, 'ding')]


# ================================================================================================ 7 sunset
T7, E7 = E6, E6 + BAR                       # 2.4 s
TOWER7 = (1250, 865, 230, 590)              # x (middle), ground, width, height of the tower the sun sets behind


def sun7(lt):
    """the sun sinking to the right, behind the tower: it touches the tower's edge on beat 2, is gone by beat 3"""
    return light.Light(985 + 100 * lt, 360 + 95 * lt, 'dusk', 1.0, r=30, far=True)


@shot('SUNSET', T7, E7, lambda t: ['light.covered', 'light.flare', 'light.cast'])
def sunset(ctx, t, lt):
    """wide: she stands small on the roof against the city as the sun sinks behind the tower and the flare goes out"""
    D = light.day(C.mix(0.728, 0.745, C.clamp(lt / (E7 - T7))), horizon=880)
    L = sun7(lt)
    z = 1.12 - 0.12 * C.inout(C.clamp(lt / (E7 - T7)))       # the camera pulls back
    tx, ty, tw, th = TOWER7
    tower = lambda: B.tower(ctx, tx, ty, tw, th, col='night', mast=True, shadow=False, t=t, lit=0.25)
    with view(ctx, z, 900, 560):
        light.sky(ctx, D, t, discs=False)
        sun_disc(ctx, L, 7.0, 0.7)
        city(ctx, D, t, 830)
        tower()
        with C.bleed():                                         # the tower's glass takes the dusk, not the noon sky
            C.rect(ctx, tx - tw / 2 - 4, ty - th, tw + 8, th, C.alpha(C.mixc(S.col('night'), S.col('dusk'), 0.25), 0.5))
        cover = light.covered(ctx, L, lambda: ctx.rectangle(tx - tw / 2, ty - th, tw, th))
        Lc = L.times(1 - cover)
        with C.bleed():                                         # the roof: its far parapet and the deck she stands on
            deck = C.mixc(S.col('night'), S.col('dusk'), 0.18)
            C.rect(ctx, -900, 860, C.W + 1800, 900, deck)
            C.rect(ctx, -900, 846, C.W + 1800, 22, C.mixc(S.col('night'), S.col('dusk'), 0.4), 6)
        p = F.named('stand', ST, yaw=20)
        man = her(ctx, 560, 990, 250, p, yaw=20, expr=F.expr_at([(0, 'happy'), (1.9, 'neutral')], lt), t=t,
                  look_at=(L.x, L.y))
        light.cast(ctx, Lc, man, ground=990, a=0.38)
        man.paint(ctx)
        light.shade(ctx, L, man, a=0.3)
        light.rim(ctx, Lc, man, w=4)
        light.ambient(ctx, D, 0.5)
        light.flare(ctx, L, cover)
    return D


CUES += [(T7 + BEAT * 2, 'blip'), (T7 + BEAT * 3, 'sad')]


# ================================================================================================ 8 switch
T8, E8 = E7, E7 + 3 * BEAT                  # 1.8 s
H8 = 2200
SW8 = (1240, 560)                           # the switch on the wall: her fingertip lands on it


def switch_plate(ctx, x, y, s, on):
    """a wall switch, its plate s px tall centred on (x, y); the rocker tips from up to down as on goes 0 to 1"""
    plate = C.mixc(S.paper, S.col('wall'), 0.25)
    C.rrect(ctx, x - s * 0.36, y - s / 2, s * 0.72, s, s * 0.08)
    C.fill(ctx, plate)
    w, h = s * 0.3, s * 0.5
    C.rrect(ctx, x - w / 2, y - h / 2, w, h, s * 0.04)
    C.fill(ctx, C.mixc(plate, S.ink, 0.12))
    lit_top = C.mixc(plate, S.paper, 0.6)
    lo = C.mixc(plate, S.ink, 0.25)
    half = h / 2
    C.rect(ctx, x - w / 2 + 3, y - half + 3, w - 6, half - 3, C.mixc(lit_top, lo, on), s * 0.03)
    C.rect(ctx, x - w / 2 + 3, y, w - 6, half - 3, C.mixc(lo, lit_top, on), s * 0.03)


def press8(lt):
    """how far her hand has come to the switch (0..1) and how far it presses in"""
    return ramp(lt, 0.05, 0.55, C.out_cubic), math.sin(math.pi * C.clamp((lt - 0.5) / 0.25))


def arm8(lt):
    """her pose: the left hand comes up to the switch with a finger out, presses it, and stays"""
    come, push = press8(lt)
    p = F.named('stand', ST)
    up = copy.deepcopy(p)
    F.arm_to(ST, up, 'L', (C.mix(1.0, 1.6, come) + 0.07 * push, -0.25, -HU * C.mix(0.52, 0.74, come)), pole=(-0.2, 1.0, 0.8))
    p['armL'] = up['armL']
    p['handL'] = F.hand_shape((None, 'point', C.clamp(come * 1.3)))
    return p


_FOOT8 = {}


def foot8():
    """where her feet must be (far below the frame) for her fingertip to land on the switch"""
    if not _FOOT8:
        r = F.person(cairo.Context(cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None)), 0, 0, H8, WHO, arm8(2.0),
                     yaw=15, seed=3)
        gx, gy = F.grip(r, 'L')[:2]
        _FOOT8['xy'] = (SW8[0] - gx - 108, SW8[1] - gy + 112)
    return _FOOT8['xy']


@shot('A SWITCH', T8, E8, lambda t: ['light.warm_up', 'light.dark', 'light.rim'])
def switch(ctx, t, lt):
    """night: in the dark her hand finds the wall switch and presses it; the lamp strikes twice and comes on"""
    kp = light.warm_up(lt, 0.75, 0.9, seed=2)
    on = ramp(lt, 0.55, 0.66)
    Lp = light.Light(620, -60, 'lamp', kp, r=40)
    moon = light.Light(2400, -300, 'moon', 0.55, far=True)
    z = 1.0 + 0.05 * C.inout(C.clamp(lt / (E8 - T8)))
    with view(ctx, z, 1000, 560):
        room(ctx, 1500)
        light.window(ctx, moon, (1300, 120, 360, 520), bars=(2, 2), bar=22, a=0.4 * (1 - 0.85 * kp), throw_=160)
        switch_plate(ctx, SW8[0], SW8[1], 150, on)
        fx_, fy_ = foot8()
        man = her(ctx, fx_, fy_, H8, arm8(lt), yaw=15, expr=F.expr_at([(0, 'neutral'), (1.25, 'happy')], lt), t=t,
                  box_up=1.08)
        man.paint(ctx)
        light.dark(ctx, [light.Light(1560, 520, 'moon', 0.45), Lp], level=C.mix(0.86, 0.12, kp), reach=1700)
        light.glow(ctx, Lp, 1000, 0.22)
        light.rim(ctx, moon.times(1 - kp), man, w=10)
        light.rim(ctx, Lp, man, w=12)
    return light.day(0.9)


CUES += [(T8 + BEAT * 1, 'tick'), (T8 + BEAT * 2, 'pop')]


# ================================================================================================ 9 lamps
T9, E9 = E8, E8 + 2.25 * BAR                # 5.4 s
H9 = 520
LAMP9 = (1330, FY2 + 60)                    # the floor lamp's foot
PEND9 = (1040, -20)                         # where the pendant hangs from
X9 = 960                                    # where she stands under it


def kp9(lt):
    """the pendant: on from the last shot, faltering on beats 2 and 3, out on beat 5"""
    return light.dying(lt, 0.9, 3 * BEAT + 1.2, seed=5)


def kf9(lt):
    """the floor lamp: switched on on beat 7"""
    return light.warm_up(lt, 7 * BEAT, 0.9, seed=4)


def cam9(lt):
    """the night camera: drifting right with her toward the floor lamp"""
    return 1.0 + 0.05 * C.inout(C.clamp(lt / (E9 - T9))), C.mix(900, 1020, ramp(lt, 2.8, 4.6, C.inout)), 560


@shot('LAMPS', T9, E9, lambda t: ['light.dying', 'light.warm_up', 'light.dark', 'light.glow'])
def lamps(ctx, t, lt):
    """the room at night: the pendant dies in flickers and she looks up at it; she goes to the floor lamp, switches
    it on, and its pool takes the room"""
    D = light.day(0.92, horizon=700, cx=1500, rx=1000, ry=800)
    kp, kf = kp9(lt), kf9(lt)
    z, wx, wy = cam9(lt)
    pend = {}
    with view(ctx, z, wx, wy):
        room(ctx, FY2)
        wx0, wy0, ww, wh = WIN2
        look.block(ctx, lambda: C.rrect(ctx, wx0 - 22, wy0 - 22, ww + 44, wh + 44, 10), 'paper', shadow=False)
        with C.clip(ctx, lambda: light.panes(ctx, WIN2, (2, 2), 16)):
            light.sky(ctx, D, t)
        C.rect(ctx, wx0 - 40, wy0 + wh + 22, ww + 80, 18, C.mixc(S.paper, S.muted, 0.2), 6)
        P.curtains(ctx, wx0 + ww / 2, wy0 - 34, ww + 150, wh + 110, drawn=0.06, t=t, col='soft')
        P.picture(ctx, 1240, 250, 230, 170, kind='hills')
        P.plant(ctx, 1640, FY2 + 40, 300, t=t, seed=2)
        moon = light.Light(D.light.x, D.light.y, 'moon', 0.5, far=True)
        light.window(ctx, moon, WIN2, floor=FY2, bars=(2, 2), bar=16, a=0.35)
        lamp = P.floor_lamp(ctx, LAMP9[0], LAMP9[1], 460, lit=kf, t=t)
        pend.update(P.pendant(ctx, PEND9[0], PEND9[1], 300, 130, lit=kp, t=t))
        # she: under the pendant; looks up as it falters, then two steps to the floor lamp and a hand to its switch
        go = ramp(lt, 3.5, 4.1, C.inout)
        k = px_of(H9)
        x, y = C.mix(X9, LAMP9[0] - 170, go), FY2 + 95
        sx_, sy_ = lamp['shade'] if isinstance(lamp, dict) and 'shade' in lamp else (LAMP9[0], LAMP9[1] - 400)
        if lt < 3.5:
            p = F.named('stand', ST)
            yaw = F.turn_yaw(lt, 0.2, 60, 80, 0.4)
        elif lt < 4.1:
            p = F.walk(ST, (x - X9) / k, yaw=0)
            yaw = 0
        else:
            p = F.named('stand', ST)
            reach = ramp(lt, 4.1, 4.5, C.out_cubic) * (1 - ramp(lt, 5.0, 5.4, C.inout))
            if reach > 0:
                up = copy.deepcopy(p)
                F.arm_to(ST, up, 'L', ((sx_ - 30 - x) / k, -0.3, (sy_ + 70 - y) / k), pole=(-0.2, 1.0, 0.8))
                a0, a1 = p['armL'], up['armL']
                p['armL'] = {kk: a0.get(kk, 0.0) + (a1[kk] - a0.get(kk, 0.0)) * reach for kk in a1}
                p['handL'] = F.hand_shape((None, 'fist', C.clamp(reach * 1.4)))
            yaw = 0 if lt < 4.6 else F.turn_yaw(lt, 4.6, 0, 70, 0.45)
        look_up = 1.2 < lt < 3.6
        gaze = (pend['shade'][0], pend['shade'][1]) if look_up and 'shade' in pend else None
        expr = F.expr_at([(0, 'happy'), (1.3, 'confused'), (3.2, 'worried'), (5.0, 'happy')], lt)
        man = her(ctx, x, y, H9, p, yaw=yaw, expr=expr, t=t, look_at=gaze)
        Lp = light.Light(pend['shade'][0], pend['shade'][1] + 30, 'lamp', kp, r=30) if 'shade' in pend else light.Light(PEND9[0], 300, 'lamp', kp)
        Lf = light.Light(sx_, sy_, 'lamp', kf, r=30)
        for L_ in (Lp, Lf):
            light.cast(ctx, L_, man, ground=y, a=0.4)
        man.paint(ctx)
        light.dark(ctx, [light.Light(wx0 + ww / 2, wy0 + wh / 2, 'moon', 0.4), Lp, Lf], level=0.86, reach=700)
        for L_ in (Lp, Lf):
            light.glow(ctx, L_, 260, 0.5)
            light.glow(ctx, L_, 380, 0.4, at=(L_.x, FY2 + 80), ry=70)
            light.rim(ctx, L_, man, w=6)
        if lt > 3 * BEAT + 1.3:
            vfx.emote(ctx, t, T9 + 3 * BEAT + 1.3, x + 60, y - H9 - 40, kind='question', size=80, col='lamp', hold=0.8)
    _LAMP9['xy'] = to_screen(z, wx, wy, sx_, sy_)
    return D


_LAMP9 = {}
CUES += [(T9 + BEAT * 2, 'tick'), (T9 + BEAT * 3, 'tick'), (T9 + BEAT * 5, 'thud'), (T9 + BEAT * 7, 'tick'), (T9 + BEAT * 8, 'pop')]


# ================================================================================================ 10 title
T10, E10 = E9, E9 + 2 * BAR                 # 4.8 s


def sun10(lt):
    """the next day's sun, coming up from below the word: low and far to the side, then higher and nearer the middle"""
    u = C.inout(C.clamp((lt - 1.0) / 3.2))
    return light.Light(C.mix(600, 860, u), C.mix(1090, 780, u), 'dawn', C.clamp((lt - 0.9) / 0.6), r=60)


@shot('', T10, E10, [])
def title(ctx, t, lt):
    """the title: LIGHT stands in the dark; the next day's sun comes up behind it, and its long shadow swings and
    shortens as the sun rises"""
    D = light.day(C.mix(0.205, 0.262, C.inout(C.clamp(lt / (E10 - T10)))), horizon=980, cx=900, rx=700, ry=600)
    light.sky(ctx, D, t, discs=False)
    sun = sun10(lt)
    sun_disc(ctx, sun, 7.0, 0.8)
    with C.bleed():
        C.rect(ctx, -60, 980, C.W + 120, 200, C.mixc(S.col('night'), S.ink, 0.3))
    land = C.smooth(C.clamp((lt - BEAT * 0.6) / (BEAT * 0.6)))          # the word lands on beat 1
    s = C.mix(1.25, 1.0, C.out_back(land))
    ctx.save()
    ctx.translate(960, 600); ctx.scale(s, s); ctx.translate(-960, -600)
    word = lambda: C.text_path(ctx, 'LIGHT', 960, 640, 230, 'display')
    rise = C.inout(C.clamp((lt - 1.0) / 3.2))
    light.long_shadow(ctx, sun, word, a=0.34 * land * sun.k, length=C.mix(560, 150, rise))   # long while the sun is low
    C.group(ctx, lambda: C.text(ctx, 'LIGHT', 960, 640, 230, S.paper, fname='display'), land)
    ctx.restore()
    light.ambient(ctx, D, 0.3)
    return D


CUES += [(T10 + BEAT * 1, 'thud'), (T10 + BEAT * 3, 'riser'), (T10 + BEAT * 7, 'ding')]


# ================================================================================================ the overlay
SEAM_HALF = {}


def labels_alpha(t, t0, t1):
    """how much of a shot's heading and names shows at t: in after the seam that opens the shot, out before the one
    that closes it (they never ride through a seam)"""
    a0 = t0 + SEAM_HALF.get(t0, 0.0) + 0.05
    a1 = t1 - SEAM_HALF.get(t1, 0.0) - 0.05
    if t1 >= DUR - 1e-6:
        a1 = DUR + 1.0
    return min(ramp(t, a0, a0 + 0.25), 1 - ramp(t, a1 - 0.25, a1))


def overlay(ctx, t):
    """the shot's heading at the top left and the functions at work at the foot, above the seams"""
    for t0, t1, title, names in LABELS:
        if not (t0 - 0.5 <= t < t1 + 0.5):
            continue
        a = labels_alpha(t, t0, t1)
        if a <= 0.01:
            continue
        ns = names(t) if callable(names) else names

        def draw():
            if title:
                w, _ = C.pill_size(title, 34, 'display')
                look.pill(ctx, title, 96 + w / 2, 100, 34, fill='ink', col='paper', fname='display', shadow=False, tag='heading')
            x = 96
            for i, n in enumerate(ns):
                w, _ = C.pill_size(n, 27, 'mono')
                look.pill(ctx, n, x + w / 2, 990, 27, fill='paper', col='ink', fname='mono', shadow=False, tag=f'name {i}')
                x += w + 18
        C.group(ctx, draw, a)


DUR = SHOTS[-1][1]
TRACK = Track(**music.grid(DUR, 'dreamy', BPM))


def _lamp9_screen():
    """where the floor lamp's shade is on the screen at the end of the lamps shot: the title irises open from it"""
    rs = cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None)
    sx_, sy_ = P.floor_lamp(cairo.Context(rs), LAMP9[0], LAMP9[1], 460, lit=1.0)['shade']
    z, wx, wy = cam9(E9 - T9)
    return to_screen(z, wx, wy, sx_, sy_)


_D2 = day2(0.0).light
SEAMS = {
    E1: tr.match((day1(E1 - T1).light.x, day1(E1 - T1).light.y), to_screen(*cam2(0.0), _D2.x, _D2.y), dur=0.6),   # the sun on the hill becomes the sun in the window
    E2: tr.flash(0.4, col='paper'),                                                          # the noon glare
    E4: tr.leak(0.8, col='sun', col2='dusk'),                                                # warm light sweeps into the woods
    E5: tr.match((sun5(E5 - T5).x, sun5(E5 - T5).y), sun6(), dur=0.6),                       # the sun in the leaves becomes the sun over the city
    E7: tr.dissolve(0.6),                                                                    # dusk goes to night
    E9: tr.iris(0.6, *_lamp9_screen(), ring='lamp', ring_w=14),                              # the title opens from the lamp
}
for tc, sm in SEAMS.items():
    SEAM_HALF[tc] = sm.dur / 2


def post(fr, t):
    return fx.vignette(fr, 0.14)
