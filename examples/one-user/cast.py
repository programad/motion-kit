"""The cast and props of the song video "One User". Cut-paper people, no outlines, a pink hard shadow.

    python examples/one-user/cast.py out/one-user-cast.png      # the review sheet: look at it before any film

Everything here is drawn by the same engine as the promo ad next door; only brand.json and these functions differ.
"""
import math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, faces, style, widgets as W

S = style.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'brand.json'))
PRODUCT = 'DASHBOARDBOARD'

# who wears what: body colour, hair colour
WHO = {'founder': ('primary', 'soft'), 'mom': ('secondary', 'muted'), 'dad': ('accent', 'muted')}


def flat(ctx, path_fn, col):
    """a shape with no shadow of its own (a part of something that already has one)"""
    look.block(ctx, path_fn, col, shadow=False)


def person(ctx, x, y, s=1.0, who='founder', expr='neutral', t=0.0, look_at=(0.0, 0.0), hands=(), tilt=0.0, talk=0.0, seed=0, logo=False, tag=None):
    """A bust: shoulders, head, face. x, y = the middle of its lower edge; 430 px tall at s = 1.
    hands: up to two (dx, dy) points, from the middle of the chest, where a hand is. tilt leans the head.
    expr: an expression, or a plan [(t0, name), ...] whose changes are eased (faces.expr_at)."""
    body, hair = WHO[who]
    sway = 0.012 * C.wob(t, 0.23, seed * 1.7)                       # a slow side-to-side life, never a bounce
    with C.at(ctx, x, y, scale=s, rot=sway):
        def sil():
            C.rrect(ctx, -160, -235, 320, 300, 112)
            ctx.new_sub_path(); ctx.arc(0, -330, 95, 0, C.TAU)
        with C.clip(ctx, lambda: ctx.rectangle(-400, -700, 800, 740)):  # a little past the lower edge: a hop never lifts it off its frame
            look.block(ctx, sil, body)                              # one shadow for the whole figure
            if who == 'founder':                                    # the hood, behind the head
                flat(ctx, lambda: ctx.arc(0, -318, 122, 0, C.TAU), C.shade(S.col(body), -0.22))
            flat(ctx, lambda: C.rrect(ctx, -160, -235, 320, 300, 112), body)
            if who == 'founder':
                for sx in (-1, 1):                                  # hood strings
                    C.line(ctx, [(sx * 26, -226), (sx * 30, -150)], S.paper, 7)
                if logo:
                    flat(ctx, lambda: C.rrect(ctx, -46, -150, 92, 92, 18), 'ink')
                    C.text_box(ctx, 'D', -46, -150, 92, 92, 52, S.accent, 'display')
            elif who == 'mom':                                      # a string of pearls
                for i in range(7):
                    a = math.pi * (0.2 + 0.6 * i / 6)
                    C.circle(ctx, 78 * math.cos(a), -246 + 44 * math.sin(a), 9, S.paper)
            else:                                                   # a shirt collar
                for sx in (-1, 1):
                    flat(ctx, lambda sx=sx: C.poly(ctx, [(0, -205), (sx * 62, -238), (sx * 44, -176)]), 'paper')
        with C.at(ctx, 0, -330, rot=tilt):
            if who == 'mom':                                        # hair with a bun, behind and on top
                flat(ctx, lambda: ctx.arc(0, -98, 46, 0, C.TAU), hair)
                flat(ctx, lambda: ctx.arc(0, -8, 108, 0, C.TAU), hair)
            flat(ctx, lambda: ctx.arc(0, 0, 96, 0, C.TAU), 'paper')
            if who == 'founder':                                    # a messy fringe
                flat(ctx, lambda: C.poly(ctx, [(-96, -22), (-84, -78), (-40, -104), (-52, -64), (-4, -112), (-10, -66), (44, -108), (36, -62), (84, -76), (96, -22), (40, -52), (-30, -50)]), hair)
            elif who == 'mom':
                flat(ctx, lambda: (ctx.arc(0, 0, 97, math.pi * 1.14, math.pi * 1.86), ctx.close_path()), hair)       # a fringe
            else:                                                   # hair at the sides only
                for sx in (-1, 1):
                    flat(ctx, lambda sx=sx: C.oval(ctx, sx * 92, -14, 22, 40), hair)
            faces.acting(ctx, 0, 6, 96, expr, t, seed=seed, look_at=look_at, talk=talk)
            if who == 'mom':                                        # glasses
                for sx in (-1, 1):
                    look.ink(ctx, lambda sx=sx: ctx.arc(sx * 35, -4, 26, 0, C.TAU), lw=6)
                C.line(ctx, [(-9, -6), (9, -6)], S.ink, 6)
            elif who == 'dad':                                      # a moustache over the mouth
                flat(ctx, lambda: (C.oval(ctx, -24, 26, 30, 14), C.oval(ctx, 24, 26, 30, 14)), hair)
        for hx, hy in hands:                                        # a sleeve from the shoulder to each hand
            sx = -1 if hx < 0 else 1
            C.line(ctx, [(sx * 128, -170), (hx, hy - 0)], S.col(body), 62)
            C.circle(ctx, hx, hy, 34, S.paper)
        C.log_box(ctx, -150, -430, 300, 330, tag or who)               # head and shoulders: what must stay in the picture


def avatar(ctx, x, y, r, who='founder', expr='happy', t=0.0, col='night'):
    """a profile picture: the person's head and shoulders in a circle"""
    with C.clip(ctx, lambda: ctx.arc(x, y, r, 0, C.TAU)):
        C.rect(ctx, x - r, y - r, 2 * r, 2 * r, S.col(col))
        person(ctx, x, y + r * 2.46, r / 130, who, expr, t, tag='avatar')


# ---------- the AI cofounder: a face on a laptop screen ----------
AI_FACES = ('neutral', 'happy', 'thinking', 'deadpan', 'awake', 'love', 'alarm')

def ai(ctx, x, y, s=1.0, expr='neutral', t=0.0, tag='ai', glow=0.0):
    """The cofounder lives in the laptop: two eyes and a mouth of light. x, y = the middle of the laptop's base; 250 px tall at s = 1.
    expr: one of AI_FACES, or a plan [(t0, name), ...] whose changes are eased."""
    with C.at(ctx, x, y, scale=s):
        look.block(ctx, lambda: (C.rrect(ctx, -170, -250, 340, 226, 20), C.poly(ctx, [(-150, -30), (150, -30), (200, 0), (-200, 0)])), 'muted')
        flat(ctx, lambda: C.rrect(ctx, -170, -250, 340, 226, 20), 'paper')
        flat(ctx, lambda: C.rrect(ctx, -154, -234, 308, 194, 10), C.mixc(S.col('night'), S.col('secondary'), 0.10 + 0.12 * glow))
        flat(ctx, lambda: C.rrect(ctx, -60, -18, 120, 8, 4), C.shade(S.col('muted'), -0.25))
        C.log_box(ctx, -170, -250, 340, 250, tag)
        a, b, k = faces.expr_at(expr, t)
        if a != b:
            C.group(ctx, lambda: ai_face(ctx, a, t), 1 - k)
        C.group(ctx, lambda: ai_face(ctx, b, t), k)


def ai_face(ctx, expr, t):
    """the light on the laptop's screen: two eyes and a mouth"""
    col = S.col('primary') if expr in ('love', 'alarm') else S.col('secondary')
    cy = -146
    bl = faces.blink(t, 5, 4.1)
    for sx in (-1, 1):
        ex = sx * 64
        if expr == 'happy':
            C.line(ctx, [(ex - 26, cy + 4), (ex, cy - 22), (ex + 26, cy + 4)], col, 14)
        elif expr == 'deadpan':
            flat(ctx, lambda ex=ex: C.rrect(ctx, ex - 30, cy - 7, 60, 14, 7), col)
        elif expr == 'love':
            flat(ctx, lambda ex=ex: C.heart_path(ctx, ex, cy - 4, 30), col)
        elif expr == 'thinking':
            flat(ctx, lambda ex=ex: C.rrect(ctx, ex - 22 + 12, cy - 40, 44, 58 * bl + 6, 14), col)
        elif expr in ('awake', 'alarm'):
            flat(ctx, lambda ex=ex: ctx.arc(ex, cy - 6, 34, 0, C.TAU), col)
            flat(ctx, lambda ex=ex: ctx.arc(ex, cy - 6, 13, 0, C.TAU), 'night')
        else:
            flat(ctx, lambda ex=ex: C.rrect(ctx, ex - 22, cy - 34 * bl, 44, 62 * bl + 6, 14), col)
    my = -80
    if expr in ('happy', 'love'):
        C.line(ctx, [(-34, my - 8), (-14, my + 8), (14, my + 8), (34, my - 8)], col, 11)
    elif expr == 'thinking':
        for i in range(3):                                      # three dots that take turns
            C.circle(ctx, -36 + i * 36, my, 7 + 5 * max(0.0, C.wob(t, 1.3, -i * 1.3)), col)
    elif expr == 'alarm':
        flat(ctx, lambda: C.oval(ctx, 0, my, 20, 16), col)
    else:
        C.line(ctx, [(-30, my), (30, my)], col, 11)


def agent(ctx, x, y, r, t=0.0, col='soft', seed=0):
    """a little helper program: a round head with a headset and one antenna"""
    with C.at(ctx, x, y):
        C.line(ctx, [(0, -r * 0.8), (0, -r * 1.35)], S.paper, max(3, r * 0.1))
        C.circle(ctx, 0, -r * 1.4, r * 0.14, S.accent)
        look.block(ctx, lambda: C.rrect(ctx, -r, -r, 2 * r, 2 * r, r * 0.5), col, shadow_k=0.5)
        for sx in (-1, 1):
            flat(ctx, lambda sx=sx: C.rrect(ctx, sx * r * 1.02 - r * 0.14, -r * 0.3, r * 0.28, r * 0.6, r * 0.1), 'paper')
            C.circle(ctx, sx * r * 0.36, -r * 0.08, r * 0.15 * (0.25 + 0.75 * faces.blink(t, seed, 2.9)), S.ink)
        C.line(ctx, [(-r * 0.3, r * 0.42), (r * 0.3, r * 0.42)], S.ink, max(3, r * 0.1))


# ---------- props ----------
def tape(ctx, x, y, w=150, rot=-0.12, col='accent'):
    """a strip of sticky tape, to hold a note or a photo"""
    with C.at(ctx, x, y, rot=rot):
        C.rect(ctx, -w / 2, -22, w, 44, C.alpha(S.col(col), 0.82), 3)


def cup(ctx, x, y, s=1.0, t=0.0, steam=True):
    """a paper coffee cup. x, y = the middle of its base; 130 px tall"""
    with C.at(ctx, x, y, scale=s):
        look.block(ctx, lambda: C.poly(ctx, [(-44, -120), (44, -120), (34, 0), (-34, 0)]), 'paper', shadow_k=0.5)
        flat(ctx, lambda: C.poly(ctx, [(-41, -84), (41, -84), (37, -36), (-37, -36)]), 'primary')
        flat(ctx, lambda: C.rrect(ctx, -50, -134, 100, 18, 7), 'ink')
        if steam:
            for i in (-1, 1):
                C.line(ctx, [(i * 16 + 7 * C.wob(t, 0.5, k * 0.9 + i), -150 - k * 16) for k in range(4)], C.alpha(S.paper, 0.5), 6)


def heart(ctx, x, y, s, col='primary', rot=0.0):
    """a flat heart"""
    with C.at(ctx, x, y, rot=rot):
        flat(ctx, lambda: C.heart_path(ctx, 0, 0, s), col)


def flame(ctx, x, y, s, t=0.0, seed=0):
    """a small fire: two teardrops that lean a little"""
    lean = 0.08 * C.wob(t, 1.1, seed)
    with C.at(ctx, x, y, scale=s, rot=lean):
        flat(ctx, lambda: (ctx.move_to(0, -74), ctx.curve_to(46, -30, 44, 10, 0, 22), ctx.curve_to(-44, 10, -40, -26, -14, -44), ctx.curve_to(-10, -30, -4, -30, 0, -74)), 'primary')
        flat(ctx, lambda: (ctx.move_to(2, -28), ctx.curve_to(22, -6, 20, 12, 0, 16), ctx.curve_to(-18, 10, -16, -8, 2, -28)), 'accent')


def post(ctx, x, y, w, h, who='founder', handle='@founder', text=None, likes='0', t=0.0, expr='happy', tag='post', liked=0.0, body=None):
    """a post on a made-up social feed: a face, a handle, the words, a heart with a count. body(x, y, w, h) draws the middle instead of text.
    likes: the count, or (before, after, k) while it changes."""
    look.card(ctx, x, y, w, h, 'paper', tag=tag)
    r = min(h * 0.16, 62)
    avatar(ctx, x + 44 + r, y + 40 + r, r, who, expr, t)
    C.text(ctx, handle, x + 70 + 2 * r, y + 40 + r + 12, r * 0.44, S.ink, 'text', 'l')
    C.text(ctx, 'just now', x + 70 + 2 * r, y + 40 + r + 12 + r * 0.6, r * 0.3, S.muted, 'text-medium', 'l')
    bx, by, bw, bh = x + 44, y + 60 + 2 * r, w - 88, h - 2 * r - 150
    if body:
        body(bx, by, bw, bh)
    elif text:
        C.text_lines(ctx, text, bx, by, bw, bh, 64, S.ink, 'display', 'l', pad=0.1)
    hy = y + h - 52
    heart(ctx, x + 74, hy - 8, 20 * (1 + 0.25 * liked), 'primary' if liked else 'muted')
    for words, a in ((likes, 1.0),) if isinstance(likes, str) else ((likes[0], 1 - likes[2]), (likes[1], likes[2])):
        if a > 0:
            C.text(ctx, words, x + 108, hy + 10, 30, C.alpha(S.ink, C.smooth(a)), 'display', 'l')


def course(ctx, x, y, w, h, title, price='$499'):
    """a card for an online course with its price"""
    look.card(ctx, x, y, w, h, 'paper', tag=None)
    flat(ctx, lambda: C.rrect(ctx, x, y, w, h * 0.3, S.radius), 'soft')
    C.rect(ctx, x, y + h * 0.2, w, h * 0.12, S.col('soft'))
    C.text_box(ctx, 'COURSE', x, y, w, h * 0.3, h * 0.11, S.paper, 'display')
    C.text_lines(ctx, title, x, y + h * 0.32, w, h * 0.42, h * 0.13, S.ink, 'display', pad=0.5)
    look.pill(ctx, price, x + w / 2, y + h * 0.86, h * 0.09, 'accent', 'ink', 'display', shadow=False, tag='price')


def rocket(ctx, x, y, s=1.0, rot=0.0, t=0.0, fire=1.0, body='paper'):
    """it points up at rot = 0. x, y = its middle; 230 px long. body: its colour (never 'paper' on a paper card)"""
    with C.at(ctx, x, y, scale=s, rot=rot):
        if fire > 0.01:
            fl = 1 + 0.18 * C.wob(t, 9.0)
            flat(ctx, lambda: C.poly(ctx, [(-30, 86), (0, 86 + 120 * fire * fl), (30, 86)]), 'accent')
        for sx in (-1, 1):
            flat(ctx, lambda sx=sx: C.poly(ctx, [(sx * 40, 30), (sx * 86, 104), (sx * 40, 88)]), 'primary')
        look.block(ctx, lambda: (ctx.move_to(0, -124), ctx.curve_to(62, -60, 50, 40, 42, 90), ctx.line_to(-42, 90), ctx.curve_to(-50, 40, -62, -60, 0, -124)), body, shadow_k=0.6)
        flat(ctx, lambda: ctx.arc(0, -22, 24, 0, C.TAU), 'secondary')


def phone(ctx, x, y, s=1.0, rot=0.0, screen=None, tag='phone'):
    """a phone, 300 x 560 at s = 1, centred on x, y. screen(w, h) draws inside it, from its top left corner."""
    with C.at(ctx, x, y, scale=s, rot=rot):
        look.block(ctx, lambda: C.rrect(ctx, -150, -280, 300, 560, 44), 'ink')
        flat(ctx, lambda: C.rrect(ctx, -150, -280, 300, 560, 44), C.shade(S.col('muted'), -0.45))
        flat(ctx, lambda: C.rrect(ctx, -132, -262, 264, 524, 30), 'night')
        C.log_box(ctx, -150, -280, 300, 560, tag)
        if screen:
            with C.clip(ctx, lambda: C.rrect(ctx, -132, -262, 264, 524, 30)):
                ctx.translate(-132, -262); screen(264, 524)


def big_number(ctx, x, y, w, h, label, value, col='primary', tag='count', fill='paper'):
    """the counter card: a label and one huge number"""
    look.card(ctx, x, y, w, h, fill, tag=tag)
    C.text_box(ctx, label, x, y + h * 0.05, w, h * 0.2, h * 0.075, S.muted, 'display')
    C.text_box(ctx, value, x, y + h * 0.22, w, h * 0.74, h * 0.56, S.col(col), 'display', pad=0.18)


def desk(ctx, y, col='desk'):
    """a table top that runs past both edges of the screen"""
    with C.bleed():
        C.rect(ctx, -200, y, C.W + 400, C.H - y + 300, S.col(col))
        C.rect(ctx, -200, y, C.W + 400, 14, C.shade(S.col(col), 0.25))


def lockup(ctx, cx, cy, size, k=1.0):
    """the product's name with its sticker. k 0..1 slaps the sticker on."""
    look.title(ctx, PRODUCT, cx, cy + size / 2, size, 'paper')
    w = C.text_w(PRODUCT, size, 'display')
    if k > 0.01:
        with C.at(ctx, cx + w / 2 - size * 0.2, cy - size * 1.35, scale=2.2 - 1.2 * C.out_cubic(C.clamp(k)), rot=-0.16):
            C.group(ctx, lambda: look.pill(ctx, 'AI', 0, 0, size * 0.72, 'accent', 'ink', 'display', tag='ai sticker'), min(1.0, k * 3))


# ---------- the review sheet ----------
if __name__ == '__main__':
    import cairo
    out = sys.argv[1] if len(sys.argv) > 1 else 'out/one-user-cast.png'
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1920, 1620)
    ctx = cairo.Context(surf)
    look.backdrop(ctx, 0)
    for i, (who, ex) in enumerate((('founder', 'happy'), ('founder', 'worried'), ('mom', 'joy'), ('mom', 'neutral'), ('dad', 'proud'), ('dad', 'surprised'))):
        person(ctx, 190 + i * 300, 520, 0.95, who, ex, 0.3, hands=((-150, -40), (190, -330)) if i in (0, 2, 4) else (), logo=i == 0)
        look.label(ctx, f'{who}: {ex}', 190 + i * 300, 570, 20, 'paper', 'mono')
    for i, ex in enumerate(AI_FACES):
        ai(ctx, 170 + i * 262, 900, 0.68, ex, 0.4 + i)
        look.label(ctx, ex, 170 + i * 262, 950, 20, 'paper', 'mono')
    for i in range(3):
        cup(ctx, 120 + i * 110, 1250, 1.0, i)
    agent(ctx, 520, 1180, 60, 0.5)
    heart(ctx, 660, 1180, 40); flame(ctx, 760, 1210, 1.0)
    rocket(ctx, 900, 1150, 0.8, 0.5, 0.2)
    phone(ctx, 1110, 1260, 0.6, 0.06)
    post(ctx, 1280, 1000, 540, 330, text='Building in public', likes='0', t=0.3)
    course(ctx, 80, 1330, 260, 250, 'HOW TO GROW')
    big_number(ctx, 400, 1330, 300, 250, 'TOTAL USERS', '1')
    with C.at(ctx, 1200, 1480):
        lockup(ctx, 0, 0, 62, 1.0)
    tape(ctx, 1550, 1000)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    surf.write_to_png(out); print(out)
