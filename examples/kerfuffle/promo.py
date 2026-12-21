"""Kerfuffle: a 54 second promo ad. Voice-over, a music bed, ten shots.

    python -m motionkit.render examples/kerfuffle/promo.py --check
    python -m motionkit.render examples/kerfuffle/promo.py --sheet out/promo-sheet.png
    python -m motionkit.render examples/kerfuffle/promo.py --out out/kerfuffle-promo.mp4

How it is put together (the same order for any film):
  1. the voice-over came first; timing/promo/words.json holds when every word is said
  2. every picture event is placed with T.at('some words'), never with a typed number
  3. cuts sit on the beats of the music bed (T.beat_near), so the edit moves with the music
"""
import math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, faces, widgets as W, lyrics, fx
from motionkit.timing import Track
from motionkit.camera import Camera
from motionkit import transitions as tr
import cast
from cast import S, blip, member, gary, say, name_tag

DUR = 55.0
FADES = (0.5, 1.0)
BED_SKIP = 5.64                      # the bed is 59.64 s long: skip its start so that its last note lands where the fade to black begins
TRACK = T = Track.load('timing/promo', beats_from='timing/bed', beats_offset=-BED_SKIP)     # TRACK: the renderer checks the cuts against it
AUDIO = [dict(file='audio/narration.mp3', gain=0),
         dict(file='audio/bed.mp3', gain=-15, skip=BED_SKIP, fade_in=0.3)]
CAM = Camera()
at, cut = T.at, T.beat_near

# ---------- the cuts: each on the beat nearest to where the voice starts the next idea ----------
c1 = cut(at('3 of them') - 0.1)
c2 = cut(at('Introducing'))
c3 = cut(at('The community platform') - 0.1)
c4 = cut(at('Lurker Thaw') - 0.1)
c5 = cut(at('Tumbleweed Alerts'))
c6 = cut(at('Gary Detection'))
c7 = cut(at('The results'))
c8 = at('Kerfuffle cannot') - 0.04
c9 = cut(at('Side effects') - 0.1)
c10 = cut(at('Kerfuffle', 3) + 0.1)
OFFBEAT = {c8: 'the voice runs on without a pause here; the cut follows the sentence'}


def feature(ctx, t, t0, n, name):
    """the name of a feature, top left: it slides in when the voice names it"""
    k = C.enter(t, t0, 0.35)
    with C.at(ctx, 110 - (1 - k) * 700, 96):
        look.label(ctx, f'FEATURE {n} OF 3', 4, 0, 24, 'muted', 'mono', 'l')
        w, h = C.pill_size(name, 46, 'display')
        look.pill(ctx, name, w / 2, 70, 46, 'ink', 'paper', 'display')


def lurkers(ctx, t, rows, cols, r, x0, y0, dx, dy, drift=0.0, dim=1.0):
    """a wall of sleeping members, drifting sideways. It crosses the screen edge on purpose."""
    with C.bleed():
        span = cols * dx
        for j in range(rows):
            for i in range(cols):
                x = (x0 + i * dx + (dx / 2 if j % 2 else 0) - drift * (1 + 0.15 * j)) % span - dx
                C.group(ctx, lambda x=x, i=i, j=j: member(ctx, x, y0 + j * dy, r, asleep=True, t=t + i * 0.7 + j * 1.3, seed=i * 7 + j), dim)


# ---------- 1. the hook: 4,000 members, all asleep ----------
def hook(ctx, t):
    look.backdrop(ctx, t)
    lurkers(ctx, t, 5, 9, 76, 60, 96, 232, 222, drift=120 + t * 46)
    look.card(ctx, 470, 300, 980, 480, 'paper', 44, 'count')
    C.text_box(ctx, 'YOUR COMMUNITY HAS', 470, 330, 980, 90, 30, S.muted, 'text')
    n = C.mix(3200, 4000, C.out_cubic(C.lin(t, -1.2, at('4,000') + 0.75)))
    hit = at('4,000') + 0.75
    with C.at(ctx, 960, 540, scale=1 + 0.06 * C.spring(t, hit, 3.0, 6.0)):
        look.title(ctx, W.commas(n), 0, 78, 156, 'primary')
    k = C.land(t, at('members') + 0.12, 0.3)
    if k > 0.01:
        with C.at(ctx, 960, 706, scale=k):
            look.pill(ctx, 'MEMBERS', 0, 0, 44, 'accent', 'ink', 'display')


# ---------- 2. three of them talk ----------
def three(ctx, t):
    look.backdrop(ctx, t)
    lurkers(ctx, t, 5, 9, 76, 60, 96, 232, 222, drift=120 + t * 46, dim=0.22)
    n = C.mix(4000, 3, C.out_cubic(C.lin(t, c1 - 0.1, at('3 of them') + 0.35)))
    w, h = C.pill_size('TALKING: 4,000', 46, 'display')
    look.card(ctx, 960 - w / 2, 110 - h / 2 + 20, w, h, 'ink', h / 2, 'talking')
    C.text_box(ctx, f'TALKING: {W.commas(n)}', 960 - w / 2, 130 - h / 2, w, h, 46, S.paper, 'display')
    X, Y, R_ = (370, 860, 1350), 600, 160
    slots = ((X[0], 'secondary', 'you', 'YOU', at('One is you') + 0.3), (X[1], 'soft', 'bot', 'A BOT', at('a bot') + 0.1), (X[2], 'accent', 'gary', 'GARY', at('Gary')))
    for i, (x, col, kind, name, hit) in enumerate(slots):
        y, r = Y, R_
        k = C.land(t, hit, 0.3)
        if k < 0.99:                                         # the empty seat, with a question mark
            wob = 0.05 * C.wob(t, 5.0) if (kind == 'gary' and t > at('And one')) else 0.0
            def seat():
                with C.at(ctx, x, y, rot=wob):
                    look.block(ctx, lambda: C.rrect(ctx, -r, -r, 2 * r, 2 * r, r * 0.46), C.mixc(S.bg, S.muted, 0.25), shadow=False)
                    look.label(ctx, '?', 0, 52, 104, 'muted', 'display')
            C.group(ctx, seat, 1 - k)
        if k > 0.01:
            big = 1 + (0.55 * (1 - C.out_cubic(C.lin(t, hit - 0.3, hit))) if kind == 'gary' else 0)
            with C.at(ctx, x, y, scale=max(k, 0.01) * big):
                if kind == 'gary':
                    gary(ctx, 0, 0, r, 'joy', t, online=True)
                else:
                    member(ctx, 0, 0, r, col, 'happy' if kind == 'you' else 'deadpan', t, seed=i, kind=kind, online=True)
            name_tag(ctx, name, x, y + r + 74, 34, 'paper', C.lin(t, hit + 0.05, hit + 0.35))
    say(ctx, 'Welcome!', X[0] + 110, Y - 175, 36, C.lin(t, at('you', 1, 5.0) + 0.1, at('you', 1, 5.0) + 0.4))
    say(ctx, 'beep.', X[1] + 110, Y - 175, 36, C.lin(t, at('bot') + 0.3, at('bot') + 0.6), fname='mono')
    g = at('Gary')
    for i, (msg, dx, dy, tail) in enumerate((('Great point!', 120, -180, 'bl'), ('+1', 215, -20, 'bl'), ('So true!', 190, 50, 'tl'))):
        say(ctx, msg, X[2] + dx, Y + dy, 34, C.lin(t, g + 0.12 + i * 0.14, g + 0.42 + i * 0.14), ('paper', 'secondary', 'soft')[i], tail)

CAM.punch(at('Gary'), 0.05).shake(at('Gary'), 0.7)


# ---------- 3. the logo ----------
def sunburst(ctx, t, col='accent', ray='paper', a=0.35):
    look.backdrop(ctx, t, col, pattern='none')
    with C.bleed():
        C.group(ctx, lambda: look.burst(ctx, C.W / 2, C.H / 2, 0, 1600, 16, ray, rot=t * 0.25), a)

def logo(ctx, t):
    sunburst(ctx, t)
    hit = at('Kerfuffle')
    k = C.lin(t, c2, c2 + 0.3)
    if k > 0.01:
        with C.at(ctx, 1210, 310, scale=C.out_back(k)):
            look.pill(ctx, 'INTRODUCING', 0, 0, 34, 'ink', 'paper', 'text')
    cast.wordmark(ctx, 1210, 530, 172, C.lin(t, hit - 0.25, hit + 0.55), t)
    land = hit - 0.05
    y = 900 + (1 - C.out_cubic(C.lin(t, c2 - 0.05, land))) * 520
    blip(ctx, 300, y, 1.4, 'joy', t, wave=C.lin(t, land, land + 0.3), squash=0.5 * C.spring(t, land, 2.6, 6.0))
    look.confetti(ctx, t, hit, 70, seed=3)

CAM.punch(at('Kerfuffle'), 0.06).shake(at('Kerfuffle'), 0.6)


# ---------- 4. tired of talking to themselves ----------
TALK = lyrics.Block(T.find('tired of talking to themselves'), (1060, 120, 760, 520), rows=[2, 1, 2], enter='slam', accent={'themselves'}, t1=c4, fade=0.0)

def alone(ctx, t):
    look.backdrop(ctx, t)
    bx, by, bw, bh = W.window(ctx, 110, 110, 880, 860, '# general')
    rows = ((c3 - 1, 'Welcome, everyone!', 'happy'), (at('community platform') + 0.1, 'Anyone here?', 'neutral'), (at('people who'), 'Hello?', 'worried'),
            (at('tired'), 'ok. good talk.', 'sad'), (at('themselves'), 'Great point, me.', 'deadpan'))
    for i, (t0, msg, ex) in enumerate(rows):
        k = C.lin(t, t0, t0 + 0.3)
        if k > 0.01:
            W.chat_row(ctx, bx + 36, by + 36 + i * 150, bw - 72, 'You  ·  11 months ago' if i == 0 else 'You', msg, k=k, h=128,
                       avatar=lambda c, ax, ay, ar, ex=ex, i=i: member(c, ax, ay, ar, 'secondary', ex, t, seed=i, kind='you'), tag=f'row{i}')
    TALK.draw(ctx, t)
    blip(ctx, 1440, 990, 1.2, 'worried' if t < at('themselves') else 'sad', t, look_at=(-1, -0.2))


# ---------- 5. Lurker Thaw ----------
def thaw(ctx, t):
    look.backdrop(ctx, t)
    feature(ctx, t, c4, 1, 'LURKER THAW')
    on = C.smooth(C.lin(t, at('gently'), at('gently') + 0.6))
    melt = C.smooth(C.lin(t, at('warms'), at('types') - 0.1))
    cx, cy, r = 1010, 640, 150
    cast.lamp(ctx, 420, 930, on, t, h=560)
    hi = at('hi')
    awake = C.lin(t, at('one of them'), at('one of them') + 0.4)
    ex = 'happy' if t > hi else 'surprised' if awake > 0.5 else 'sleepy'
    col = C.mixc(C.mixc(S.muted, S.paper, 0.45), S.sky, C.smooth(awake))
    member(ctx, cx, cy, r, col, ex, t, seed=5, asleep=awake < 0.5, online=None if awake < 0.5 else True, tag='lurker')
    cast.ice_cube(ctx, cx, cy, r, melt)
    ty = at('types')
    if ty <= t < hi:                                         # typing: three dots that swell in turn
        k = C.lin(t, ty, ty + 0.3)
        with C.at(ctx, cx + 110, cy - 190, scale=C.out_back(k)):
            look.bubble(ctx, -20, -110, 190, 84, 'paper', 'bl', r=42, tag='typing')
            for i in range(3):
                C.circle(ctx, 30 + i * 45, -68, 9 + 5 * max(0, C.wob(t, 1.6, -i * 1.2)), S.muted)
    k = C.lin(t, hi, hi + 0.35)
    if k > 0.01:
        with C.at(ctx, cx + 110, cy - 190, scale=C.out_back(k) * (1 + 0.05 * C.spring(t, hi + 0.3))):
            look.bubble(ctx, -20, -250, 330, 220, 'accent', 'bl', r=70, tag='hi')
            look.title(ctx, 'hi', 145, -92, 120, 'paper')
    blip(ctx, 1600, 960, 1.05, 'joy' if t > hi else 'happy', t, wave=C.lin(t, hi, hi + 0.3), look_at=(-1, -0.3))


# ---------- 6. Tumbleweed Alerts ----------
def tumble(ctx, t):
    look.backdrop(ctx, t)
    feature(ctx, t, c5, 2, 'TUMBLEWEED ALERTS')
    bx, by, bw, bh = W.window(ctx, 110, 250, 1090, 720, '# general')
    C.text_box(ctx, 'No messages yet.', bx, by + 40, bw, 80, 30, S.muted, 'text-medium')
    floor = by + bh - 40
    C.rect(ctx, bx + 30, floor, bw - 60, 6, C.mixc(S.paper, S.muted, 0.5), 3)
    x = C.mix(bx + 150, bx + bw - 150, C.lin(t, c5 - 0.5, c6 + 0.5))
    for i in range(4):                                       # dust behind it
        a = (t * 1.2 + i * 0.25) % 1.0
        C.circle(ctx, x - 110 - a * 90, floor - 14 - a * 26, 16 * (1 - a) + 4, C.alpha(S.col('dust'), 0.8 * (1 - a)))
    cast.tumbleweed(ctx, x, floor - 96, 96, roll=(x - bx) / 96)
    q = at('quiet')
    k = C.lin(t, q, q + 0.4)
    if k > 0.01:
        W.toast(ctx, '#general has gone quiet', 1540, 300, 26, 'ink', 'paper', 'primary', k)
    m = at('11 months')
    k = C.land(t, m + 0.1, 0.3)
    if k > 0.01:
        with C.at(ctx, 1540, 500, scale=k * (1 + 0.05 * C.spring(t, m + 0.1)), rot=-0.04):
            W.stat(ctx, -260, -125, 520, 250, 'quiet for', '11 MONTHS', 'accent', 'ink')
    blip(ctx, 1540, 1000, 0.92, 'deadpan' if t > m else 'surprised' if t > q else 'neutral', t, look_at=(-1, 0) if t < m else (0, 0))

CAM.punch(at('11 months') + 0.1, 0.04)


# ---------- 7. Gary Detection ----------
REPLIES = (('+1', 1020, 470, 'br'), ('Great point!', 1130, 360, 'br'), ('So true!', 1420, 350, 'bl'), ('Following.', 1500, 480, 'bl'),
           ('First!', 1080, 800, 'tr'), ('This.', 1160, 900, 'tr'), ('100%', 1430, 910, 'tl'), ('Agreed!', 1540, 780, 'tl'))

def detect(ctx, t):
    look.backdrop(ctx, t)
    feature(ctx, t, c6, 3, 'GARY DETECTION')
    xs, y, r = (330, 645, 960, 1275, 1590), 640, 112
    gi = 3
    found = at('member')
    scan = C.inout(C.lin(t, at('finds') - 0.2, found))
    for i, x in enumerate(xs):
        if i == gi:
            gary(ctx, x, y, r, 'proud' if t > at('badge') else 'joy', t, online=True, talk=0.6 * max(0, C.wob(t, 3.0)) if at('replies') < t < at('and gives') else 0)
        else:
            member(ctx, x, y, r, asleep=True, t=t, seed=i + 3)
    sx = C.mix(xs[0], xs[gi], scan)
    lock = C.lin(t, found, found + 0.3)
    col = C.mixc(S.ink, S.primary, lock)
    q = r + 34 - 10 * C.out_back(lock)
    for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):       # the finder's four corners
        look.ink(ctx, lambda dx=dx, dy=dy: (ctx.move_to(sx + dx * q, y + dy * (q - 50)), ctx.line_to(sx + dx * q, y + dy * q), ctx.line_to(sx + dx * (q - 50), y + dy * q)), lw=10, col=col)
    if lock > 0.01:
        with C.at(ctx, xs[gi], y - r - 86, scale=C.out_back(lock)):
            look.pill(ctx, 'GARY FOUND', 0, 0, 28, 'primary', 'paper', 'text')
    r0 = at('replies')
    for i, (msg, bx, by, tail) in enumerate(REPLIES):
        t0 = r0 + i * (at('EVERYTHING') + 0.5 - r0) / len(REPLIES)
        k = C.lin(t, t0, t0 + 0.3)
        if k > 0.01:
            p = C.out_cubic(k)
            say(ctx, msg, C.mix(xs[gi], bx, p), C.mix(y, by, p), 32, k, ('paper', 'secondary', 'soft')[i % 3], tail)
    b = at('badge')
    k = C.land(t, b + 0.1, 0.3)
    if k > 0.01:
        with C.at(ctx, xs[gi] + 100, y + 130, scale=k * (1 + 0.06 * C.spring(t, b + 0.1))):
            W.badge(ctx, 0, 0, 92, 'OFFICIAL', 'GARY', rot=0.12)

CAM.shake(at('badge') + 0.1, 0.5)


# ---------- 8. the results ----------
def results(ctx, t):
    look.backdrop(ctx, t)
    k = C.lin(t, c7, c7 + 0.3)
    with C.at(ctx, 110 + 190, 120, scale=C.out_back(k)):
        look.pill(ctx, 'THE RESULTS?', 0, 0, 40, 'ink', 'paper', 'display')
    up = at('4,000', 2)
    k = C.land(t, at('Weekly') - 0.1, 0.3)
    if k > 0.01:
        pct = 4000 * C.out_cubic(C.lin(t, at('up'), up + 0.6))
        with C.at(ctx, 470, 470, scale=k * (1 + 0.05 * C.spring(t, up + 0.6))):
            W.stat(ctx, -360, -210, 720, 420, 'weekly messages', f'+{W.commas(pct)}%', 'paper', 'primary')
    # the chart: before 1, after 41
    x0, base, bw, full = 1090, 880, 230, 600
    C.rect(ctx, x0 - 60, base - 3, 760, 8, S.ink, 4)
    k1 = C.land(t, at('1...') + 0.15, 0.3)
    if k1 > 0.01:
        h1 = max(full / 41, 16) * k1
        look.block(ctx, lambda: C.rrect(ctx, x0, base - h1, bw, h1, 6), 'secondary')
        C.text_box(ctx, '1', x0, base - h1 - 96, bw, 80, 64, S.ink, 'display')
        C.text_box(ctx, 'BEFORE', x0, base + 14, bw, 56, 26, S.ink, 'text')
    a0 = at('41')
    k2 = C.out_cubic(C.lin(t, a0 - 0.15, a0 + 0.7))
    if k2 > 0.001:
        x1 = x0 + 370
        h2 = full * k2
        gk = C.out_cubic(C.lin(t, at('39'), at('39') + 0.5))      # how much of the bar has turned out to be Gary
        look.block(ctx, lambda: C.rrect(ctx, x1, base - h2, bw, h2, 10), 'secondary')
        if gk > 0.001:
            gh = h2 * 39 / 41 * gk
            with C.clip(ctx, lambda: C.rrect(ctx, x1, base - h2, bw, h2, 10)):
                C.rect(ctx, x1, base - gh, bw, gh, S.accent)
                C.rect(ctx, x1, base - gh - 3, bw, 6, S.ink)
            look.ink(ctx, lambda: C.rrect(ctx, x1, base - h2, bw, h2, 10))
            with C.at(ctx, x1 + bw / 2, base - gh / 2, scale=C.out_back(gk)):
                gary(ctx, 0, 0, 84, 'joy', t)
        C.text_box(ctx, f'{int(round(C.mix(1, 41, k2)))}', x1, base - h2 - 106, bw, 90, 72, S.ink, 'display')
        C.text_box(ctx, 'AFTER', x1, base + 14, bw, 56, 26, S.ink, 'text')
        g = at('Gary', 3)
        say(ctx, '39 of these', x1 - 10, base - 250, 30, C.lin(t, g - 0.1, g + 0.2), 'accent', 'br')
    blip(ctx, 250, 1000, 0.95, 'deadpan' if t > at('39') else 'joy', t, wave=0 if t > at('39') else C.lin(t, up, up + 0.3), look_at=(1, -0.4))


# ---------- 9. the small print ----------
def small_print(ctx, t):
    look.backdrop(ctx, t, 'soft')
    with C.at(ctx, 960, 470, rot=-0.02):
        look.card(ctx, -620, -230, 1240, 460, 'paper', 20, 'fine')
        look.label(ctx, 'THE SMALL PRINT', -570, -150, 22, 'muted', 'mono', 'l')
        C.rect(ctx, -570, -124, 1140, 4, S.muted)
        said = sum(1 for w in T.find('Kerfuffle cannot make people like you') if w.t0 <= t + 0.05)
        lines = [['*', 'KERFUFFLE', 'CANNOT', 'MAKE'], ['PEOPLE', 'LIKE', 'YOU.']]
        size = min(62, C.fit_size(' '.join(lines[0]), 1040, 62, 'display'))
        n = 0
        for i, ws in enumerate(lines):
            full = ' '.join(ws)
            x0, y0 = -C.text_w(full, size, 'display') / 2, -10 + i * size * 1.7
            C.text(ctx, full, x0, y0, size, C.alpha(S.muted, 0.28), 'display', 'l')       # the whole line, faint: nothing shifts
            k = sum(1 for j, w in enumerate(ws) if w == '*' or n + j - (1 if i == 0 else 0) < said)
            if k:
                C.text(ctx, ' '.join(ws[:k]), x0, y0, size, S.ink, 'display', 'l')            # the words said so far, on top
            n += len(ws) - (1 if i == 0 else 0)
    blip(ctx, 1560, 1010, 0.9, 'smug', t, look_at=(-1, -0.5))


# ---------- 10. side effects ----------
def effects(ctx, t):
    look.backdrop(ctx, t, 'soft')
    sw = at('swallows')
    eat = C.inout(C.lin(t, sw, at('everything', 2) + 0.5))
    k = C.lin(t, c9, c9 + 0.3)
    def header():
        with C.at(ctx, 960, 130, scale=C.out_back(k)):
            look.pill(ctx, 'SIDE EFFECTS MAY INCLUDE', 0, 0, 38, 'ink', 'paper', 'display')
    if k > 0.01:
        C.group(ctx, header, 1 - eat)
    for x in (390, 960, 1530):                                # three empty places: the screen is never bare
        C.group(ctx, lambda x=x: look.block(ctx, lambda: C.rrect(ctx, x - 250, 320, 500, 520, 36), 'paper', shadow=False), 0.22 * k * (1 - eat))
    cards = ((390, 'POTLUCKS', at('potlucks'), 'paper'), (960, 'INSIDE JOKES', at('inside jokes'), 'paper'), (1530, '# pets', at('pets'), 'accent'))
    px, py = 1530, 580
    for i, (x, name, t0, fill) in enumerate(cards[:2]):
        k = C.land(t, t0 + 0.1, 0.3)
        if k <= 0.01 or eat > 0.98:
            continue
        cx, cy, sc = C.mix(x, C.mix(px, 960, eat), eat), C.mix(580, 560, eat), max(k, 0.01) * (1 - eat)
        def one(i=i, name=name, fill=fill):
            with C.at(ctx, cx, cy, scale=sc, rot=eat * (1.2 if i == 0 else -1.2)):
                look.card(ctx, -250, -260, 500, 520, fill, 36, name)
                C.text_box(ctx, name, -250, 150, 500, 100, 40, S.ink, 'display')
                if i == 0:
                    cast.casserole(ctx, 0, -40, 1.25, t)
                else:
                    member(ctx, -105, -70, 86, 'secondary', 'joy', t, seed=1)
                    member(ctx, 105, -70, 86, 'sky', 'wink', t, seed=2)
                    say(ctx, 'you had to be there', -40, -150, 20, 1.0, 'accent', 'bl')
        one()
    k = C.land(t, cards[2][2] + 0.1, 0.3)
    if k > 0.01:
        cx, cy, sc = C.mix(px, 960, eat), C.mix(py, 560, eat), max(k, 0.01) * (1 + 0.72 * eat) * (1 + 0.04 * C.spring(t, at('everything', 2) + 0.5))
        with C.at(ctx, cx, cy, scale=sc):
            look.card(ctx, -250, -260, 500, 520, 'accent', 36, 'pets')
            C.text_box(ctx, '# pets', -250, 150, 500, 100, 44, S.ink, 'display')
            for side in (-1, 1):                              # a member with cat ears
                look.block(ctx, lambda side=side: C.poly(ctx, [(side * 100, -150), (side * 92, -230), (side * 28, -166)]), 'primary', shadow=False)
            member(ctx, 0, -70, 104, 'primary', 'love' if eat > 0.5 else 'happy', t, seed=9, tag='cat')
            for side in (-1, 1):                              # whiskers
                for j in (-1, 1):
                    look.ink(ctx, lambda side=side, j=j: (ctx.move_to(side * 60, -30 + j * 8), ctx.line_to(side * 128, -30 + j * 26)), lw=5)
            n = int(C.mix(3, 99, eat))
            with C.at(ctx, 190, -215, scale=1 + 0.5 * eat):
                look.pill(ctx, f'{n}+' if n >= 99 else str(n), 0, 0, 26, 'primary', 'paper', 'display')


# ---------- 11. the end card ----------
TAG = lyrics.Block(T.find('Finally some noise'), (380, 380, 1160, 170), rows=1, enter='slam', fill='paper', t1=DUR + 1, fade=0.0)
CROWD = [(230, 'secondary', 'hi!'), (470, 'sky', 'hey'), (710, 'soft', 'lol'), (1210, 'primary', 'pets!!'), (1450, 'secondary', 'same'), (1690, 'sky', 'welcome!')]

def end(ctx, t):
    sunburst(ctx, t)
    cast.lockup(ctx, 960, 240, 150, C.lin(t, c10 - 0.15, c10 + 0.6), t)
    TAG.draw(ctx, t)
    n0 = at('noise')
    k = C.lin(t, n0 + 0.9, n0 + 1.2)
    if k > 0.01:
        with C.at(ctx, 960, 640, scale=C.out_back(k)):
            look.pill(ctx, 'kerfuffle.example', 0, 0, 34, 'ink', 'paper', 'mono')
    f0 = at('Finally')
    for i, (x, col, msg) in enumerate(CROWD):
        t0 = f0 + i * 0.16
        k = C.out_back(C.lin(t, t0, t0 + 0.35))
        y = 928 + (1 - k) * 300
        member(ctx, x, y, 84, col, 'joy' if i % 2 else 'happy', t, seed=i + 11, online=True, tag=f'crowd{i}')
        tb = n0 + 0.3 + i * 0.35                              # they start to talk, one after another, all said 1.5 s
                                                              # before the end (the last words hold: docs/RULES.md)
        say(ctx, msg, x + 60, y - 96, 26, C.lin(t, tb, tb + 0.3), 'paper', 'bl' if i < 3 else 'br')
    gk = C.out_back(C.lin(t, f0 + 0.5, f0 + 0.85))
    gary(ctx, 960, 916 + (1 - gk) * 300, 96, 'joy', t, online=True)
    say(ctx, '+1', 1040, 916 - 96 + (1 - gk) * 300, 30, C.lin(t, n0 + 0.1, n0 + 0.4), 'accent', 'bl')
    look.confetti(ctx, t, n0, 90, seed=8, dur=3.4)

CAM.punch(c10 + 0.3, 0.05).shake(c10 + 0.3, 0.5)

SHOTS = [(0.0, c1, hook), (c1, c2, three), (c2, c3, logo), (c3, c4, alone), (c4, c5, thaw), (c5, c6, tumble),
         (c6, c7, detect), (c7, c8, results), (c8, c9, small_print), (c9, c10, effects), (c10, DUR, end)]
# the features open in an iris from Blip, alone at the end of the empty chat (a film over 20 s has a designed seam)
SEAMS = {c4: tr.iris(x=1450, y=800)}

CUES = [(at('4,000') + 0.75, 'thud', -4), (at('members') + 0.12, 'pop'), (at('One is you') + 0.3, 'pop'), (at('a bot') + 0.1, 'blip'),
        (at('Gary'), 'thud'), (at('Kerfuffle'), 'riser', -8), (at('Kerfuffle'), 'thud'), (at('tired'), 'tick'), (at('themselves'), 'sad', -4),
        (at('gently'), 'tick'), (at('types'), 'tick'), (at('hi'), 'ding'), (at('quiet'), 'blip'), (at('11 months') + 0.1, 'thud'),
        (at('member'), 'blip'), (at('badge') + 0.1, 'thud'), (at('badge') + 0.1, 'ding', -6), (at('4,000', 2) + 0.6, 'ding'),
        (at('41') + 0.7, 'pop'), (at('39'), 'sad', -5), (at('potlucks') + 0.1, 'pop'), (at('inside jokes') + 0.1, 'pop'), (at('pets') + 0.1, 'pop'),
        (at('swallows'), 'whoosh'), (c10 + 0.3, 'thud'), (at('noise'), 'ding')]
SFX_DB = -15


def post(fr, t):
    return fx.grain(fr, t, S.grain)

# Found by the first forensics pass on the rendered file (10 Dec 2026): the counter's last digits, expressions and a bar label that swap in one frame, karaoke words that darken in one frame. The film was approved as it is,
# so these are listed rather than changed; fixing them is a later round (docs/decisions.md, Forensics thresholds).
KNOWN = 'found by the first forensics pass, left as approved'
FORENSICS = [
    (0.58, 0.88, KNOWN),
    (1.32, 1.62, KNOWN),
    (1.68, 1.98, KNOWN),
    (18.78, 19.08, KNOWN),
    (19.88, 20.18, KNOWN),
    (37.32, 37.62, KNOWN),
    (40.85, 41.15, KNOWN),
    (41.35, 42.25, KNOWN),
]
