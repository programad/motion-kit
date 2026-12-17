"""KIT TOUR: one shot for each thing the kit can do to make a picture feel alive. No sound; a review film.

    python -m motionkit.render examples/kit-tour/film.py --sheet out/tour.png
    python -m motionkit.render examples/kit-tour/film.py --out out/tour.mp4

Each shot is also the kit's own regression picture: after a change to motionkit/, its contact sheet must still
look right.
"""
import math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, faces, amb, fx, depth, figure as F
from motionkit.camera import Camera
from motionkit import transitions as tr

S = style.load('brand.json')
CAM = Camera()
CAM.key(0.0, zoom=1.2).key(3.5, zoom=1.0, ease=C.out_cubic)                      # the hook: the whole picture already moving
CAM.cut(12.0, x=C.W / 2 - 160).key(17.0, x=C.W / 2 + 160, zoom=1.06)        # a slow pan for the depth shot
CAM.cut(17.0)                                                                  # and back to the whole picture
SHOTS = []


def shot(dur):
    """add the function as the next shot, `dur` seconds long"""
    def put(fn):
        t0 = SHOTS[-1][1] if SHOTS else 0.0
        SHOTS.append((t0, t0 + dur, fn))
        return fn
    return put


@shot(4.0)
def ambient(ctx, t):
    """a card rests while the world moves: light shafts, dust, glints, clouds and grass, each on its own clock"""
    look.backdrop(ctx, t, 'secondary', pattern='none')
    amb.rays(ctx, t, C.W * 0.2, -80, 7, 'paper', alpha=0.12)
    amb.clouds(ctx, t, 4, seed=3, col='paper', y=(110, 300))
    amb.specks(ctx, t, 34, seed=2, col='paper')
    amb.twinkles(ctx, t, 12, seed=5, col='accent', box=(0, 0, C.W, 600))
    look.block(ctx, lambda: ctx.rectangle(-100, 860, C.W + 200, 400), 'accent', shadow=False)
    amb.grass(ctx, t, -40, C.W + 40, 868, 90, seed=4, col='secondary')
    look.card(ctx, 610, 330, 700, 300)
    C.text_box(ctx, 'THE WORLD KEEPS MOVING', 640, 360, 640, 240, 70, S.ink, 'display')


@shot(4.0)
def hand_drawn(ctx, t):
    """the same shapes with the hand-drawn line: it wobbles, boils 8 times a second, and the colour slips off it"""
    look.backdrop(ctx, t, 'bg')
    with C.hand(1.8, 8, (4, 3)):
        for i, (col, x) in enumerate((('primary', 520), ('secondary', 960), ('accent', 1400))):
            look.block(ctx, lambda x=x: ctx.arc(x, 470, 150, 0, C.TAU), col)
        faces.face(ctx, 960, 470, 150, 'happy', t)
        look.title(ctx, 'DRAWN BY HAND', C.W / 2, 860, 110, 'primary')


@shot(4.0)
def acting(ctx, t):
    """a blob winds up, leaps, lands soft (squash), and its antenna swings after it (follow-through); a puck whips
    across with motion blur"""
    t0 = SHOTS[2][0]
    lt = t - t0
    look.backdrop(ctx, t, 'soft')
    amb.specks(ctx, t, 20, seed=8, col='paper')
    look.block(ctx, lambda: ctx.rectangle(-100, 820, C.W + 200, 400), 'accent', shadow=False)

    def pos(u):
        k = C.anticipate(u, 0.4, 1.2, back=0.08)
        x = C.mix(560, 1360, C.clamp(k, -1, 2))
        hop = math.sin(math.pi * C.clamp(k)) * 260 if 0 < k < 1 else 0.0
        return x, 820 - hop
    x, y = pos(lt)
    land = 0.4 + 1.2 * 0.62
    crouch = max(0.0, -C.anticipate(lt, 0.4, 1.2, back=0.08)) * 2.2
    sx, sy = C.squash(lt, [land], 0.24)
    sx, sy = sx * (1 + crouch * 0.6), sy * (1 - crouch * 0.6)
    lean = C.follow(lambda u: pos(u)[0], lt) - x
    with C.at(ctx, x, y, sx=sx, sy=sy):
        ant = -lean * 0.004
        ctx.save(); ctx.translate(0, -230); ctx.rotate(ant)
        look.ink(ctx, lambda: (ctx.move_to(0, 0), ctx.line_to(0, -90)), lw=7)
        look.block(ctx, lambda: ctx.arc(0, -100, 20, 0, C.TAU), 'accent')
        ctx.restore()
        look.block(ctx, lambda: (ctx.save(), ctx.translate(0, -115), ctx.scale(1.0, 1.0), ctx.arc(0, 0, 120, 0, C.TAU), ctx.restore()), 'primary')
        faces.face(ctx, 0, -125, 95, 'joy' if lt > land else 'thinking', t)

    def puck(u):
        k = C.smooth(C.lin(u - t0, 2.6, 3.1))
        px = C.mix(-200, C.W + 200, k)
        with C.at(ctx, px, 330):
            look.block(ctx, lambda: ctx.arc(0, 0, 50, 0, C.TAU), 'secondary')
    C.motion_blur(ctx, puck, t)
    C.text_box(ctx, 'WIND-UP · SQUASH · FOLLOW-THROUGH · BLUR', 160, 900, 1600, 120, 46, S.ink, 'display')


@shot(5.0)
def layers(ctx, t):
    """four depth layers under a slow camera move: far hills hazed and blurred, a mid skyline, the crisp subject,
    near leaves that cross the frame edge, darker and out of focus"""
    depth.sky(ctx, 'soft', 'bg', pool=(960, 520))
    with depth.layer(ctx, 0.2):
        depth.blurred(ctx, 3, lambda c: depth.hills(c, 600, 80, depth.haze('secondary', 'bg', 0.6), seed=1), box=(0, 380, C.W, 700))
    with depth.layer(ctx, 0.5):
        depth.skyline(ctx, 840, depth.haze('primary', 'bg', 0.55), seed=3, h=(60, 190), windows='accent', t=t)
        depth.hills(ctx, 900, 40, depth.haze('secondary', 'bg', 0.3), seed=2)
    amb.specks(ctx, t, 18, seed=6, col='paper')
    look.block(ctx, lambda: ctx.arc(960, 690, 150, 0, C.TAU), 'accent')
    faces.face(ctx, 960, 690, 150, 'happy', t)
    with depth.layer(ctx, 1.4):
        depth.blurred(ctx, 10, lambda c: depth.framers(c, t, 'secondary', darker=0.35))


@shot(4.0)
def neon(ctx, t):
    """the finish: glow and scanlines over a night skyline (post adds them)"""
    depth.sky(ctx, 'ink', 'ink')
    amb.twinkles(ctx, t, 20, seed=4, col='paper', box=(0, 0, C.W, 600))
    depth.skyline(ctx, 900, C.shade(S.ink, 0.12), seed=5, h=(120, 360), windows='accent', t=t)
    k = C.enter(t, SHOTS[4][0] + 0.3, 0.6)
    with C.at(ctx, C.W / 2, 430, scale=0.6 + 0.4 * k):
        C.text(ctx, 'AFTER HOURS', 0, 60, 150, C.alpha(S.primary, k), 'display', outline=(10, C.alpha(S.soft, k)))


@shot(4.0)
def risograph(ctx, t):
    """the finish: the picture printed as a three-ink risograph; the registration jumps on a hit (post adds it)"""
    look.backdrop(ctx, t, 'bg', pattern='none')
    amb.floaters(ctx, t, 26, seed=3, size=(14, 30))
    dx = 40 * C.noise1(t * 0.4, 2)
    look.block(ctx, lambda: ctx.arc(700 + dx, 520, 220, 0, C.TAU), 'primary', outline=False, shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, 900, 330 - dx * 0.5, 420, 420, 40), 'secondary', outline=False, shadow=False)
    look.block(ctx, lambda: C.star_path(ctx, 1250, 640, 200, 90, rot=-math.pi / 2 + 0.25 * t), 'accent', outline=False, shadow=False)
    C.text(ctx, 'PRINTED', C.W / 2, 950, 120, S.ink, 'display')


@shot(6.0)
def people(ctx, t):
    """the posable figure: one walks in with planted feet, turns to the camera and waves; the others stand, each
    with a gesture and an expression that ease in. Heights come from the builds, so the cast compares truly."""
    t0 = SHOTS[6][0]
    lt = t - t0
    look.backdrop(ctx, t, 'bg', pattern='none')
    amb.pack(ctx, t, 'air', seed=4)
    look.block(ctx, lambda: ctx.rectangle(-100, 900, C.W + 200, 400), 'soft', shadow=False, outline=False)
    tall = F.height_of('pop-sam')
    px = 500 / max(F.height_of(w) for w in ('pop-sam', 'pop-max'))                                          # px per head unit, the same for everybody
    for i, (who, x, gest, face) in enumerate((('pop-max', 290, 'cheer', 'happy'), ('pop-rui', 560, 'shrug', 'smug'),
                                              ('pop-iris', 1400, 'contra', 'surprised'), ('pop-tom', 1650, 'shrug', 'laugh'))):
        u = C.smooth(C.lin(lt, 1.0 + i * 0.35, 1.8 + i * 0.35))
        st = F.STYLES[who]
        p = F.blend(F.named('stand', st), F.named(gest, st), u)
        F.person(ctx, x, 900, F.height_of(who) * px, who, p, yaw=90,
                 expr=F.expr_at([(0, 'neutral'), (1.0 + i * 0.35, face)], lt), t=t, seed=i)
    walk_end = 3.2
    st = F.STYLES['pop-sam']
    d = min(lt, walk_end) * (960 + 150) / px / walk_end    # head units walked: from off the left edge to the middle
    x = -150 + d * px
    yaw = F.turn_yaw(lt, walk_end, 0, 90, 0.5)
    stand = F.named('stand', st)
    p = F.walk(st, d) if lt < walk_end else stand
    if lt >= walk_end:
        p = F.blend(F.blend(F.walk(st, d), stand, C.smooth(C.lin(lt, walk_end, walk_end + 0.4))), F.named('wave', st),
                    C.smooth(C.lin(lt, walk_end + 0.5, walk_end + 1.1)))
    F.person(ctx, x, 900, F.height_of('pop-sam') * px, 'pop-sam', p, yaw=yaw, expr=F.expr_at([(0, 'neutral'), (walk_end + 0.4, 'happy')], lt), t=t, seed=9)


RISO_HIT = SHOTS[5][0] + 2.0
DUR = SHOTS[-1][1]

# the day's skyline dissolves into the same city after hours: time passing in one place (a film over 20 s has a
# designed seam)
SEAMS = {17.0: tr.dissolve(0.6)}


def post(fr, t):
    """each shot's own finish: paper on the hand-drawn one, glow and scanlines on the neon one, riso on the last"""
    if SHOTS[1][0] <= t < SHOTS[1][1]:
        fr = fx.paper(fr, 0.14)
    elif SHOTS[4][0] <= t < SHOTS[4][1]:
        fr = fx.scanlines(fx.glow(fr, 0.55, 0.9), t, 0.1, roll=20)
    elif SHOTS[5][0] <= t < SHOTS[5][1]:
        kick = C.spring(t, RISO_HIT, 1.5, 6.0) ** 2 if t >= RISO_HIT else 0.0
        fr = fx.riso(fr, (S.primary, S.secondary, S.accent), S.bg, t, kick=abs(kick) * 2)
    return fr

BED = dict(mood='bright')             # a quiet music bed made in code: every demo has one (docs/RULES.md)
