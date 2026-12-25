"""One User: a 3 minute song video. Moving lyrics, cut-paper people, 35 shots, all drawn in code.

    python -m motionkit.render examples/one-user/film.py --check
    python -m motionkit.render examples/one-user/film.py --sheet out/one-user-sheet.png --cols 6
    python -m motionkit.render examples/one-user/film.py --out out/one-user.mp4 --max-mb 28

The same engine as the promo ad, with another brand.json and another cast. What is different for a song:
  - timing/words.json holds when every word is SUNG; each line becomes a lyrics.Block that its shot places
  - every cut is on a beat (timing/beats.json), just before the line starts
  - lyrics.check() stops the film if two lines in a row sit in the same part of the screen
"""
import math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, faces, widgets as W, lyrics, fx
from motionkit.timing import Track
from motionkit.camera import Camera
from motionkit import transitions as tr
import cast
from cast import S, person, avatar, ai, agent, flat, heart, flame, cup, tape, post as post_card, course, rocket, phone, big_number, desk

DUR = 177.0
TRACK = T = Track.load('timing')
AUDIO = [dict(file='audio/one-user.mp3', gain=0, fade_out=3.0)]
CAM = Camera()
at = T.at
BEAT = 60 / T.bpm

# ---------- the cuts: the last beat before each line starts ----------
cut = [0.0] + [T.beat_near(T.line(i).words[0].t0 - 0.05, before=True) for i in range(1, 33)]
INST = T.bar_near(129.4)                 # the instrumental break
END = T.bar_near(170.4)                  # the end card
def shot_end(i):
    return INST if i == 25 else END if i == 32 else cut[i + 1]

LYR = []
def L(i, box, a=0, b=None, **kw):
    """words a..b of line i as one block of moving type, held until its shot ends"""
    kw.setdefault('t1', shot_end(i) + 1)
    kw.setdefault('size', 210)
    blk = lyrics.Block(T.line(i).words[a:b], box, **kw)
    LYR.append(blk)
    return blk


# ---------- small helpers ----------
def bg(ctx, t, col='bg'):
    """the backdrop: the grid lights up a little on every beat (the world moves with the music, people do not)"""
    base = S.col(col)
    look.backdrop(ctx, t, col, tint=C.mixc(base, S.soft, 0.10 + 0.12 * T.pulse(t)))

def pop(ctx, x, y, k, fn, rot=0.0, scale=1.0, curve=C.out_back):
    """draw fn() around x, y, growing in as k goes 0..1 (a big thing: curve=C.swell, over 0.5 s)"""
    if k <= 0.01:
        return
    with C.at(ctx, x, y, scale=scale * max(0.01, curve(C.clamp(k))), rot=rot):
        C.group(ctx, fn, min(1.0, k * 3))

def bubble_in(k):
    """the scale and the strength of a speech bubble as k goes 0..1: it swells from half its size, over half a second"""
    return dict(scale=0.5 + 0.5 * C.swell(k)), C.smooth(k * 1.4)

def sparkle(ctx, x, y, r, k, col='accent'):
    pop(ctx, x, y, k, lambda: flat(ctx, lambda: C.star_path(ctx, 0, 0, r, r * 0.36, 4), col), rot=0.3 * (1 - k))

def stamp(ctx, s, x, y, size, hit, t, rot=-0.12, fill='primary', col='paper'):
    """a rubber stamp that lands ON `hit`"""
    k = C.lin(t, hit - 0.25, hit)
    if k <= 0.01:
        return
    with C.at(ctx, x, y, scale=2.4 - 1.4 * C.out_cubic(k), rot=rot):
        C.group(ctx, lambda: look.pill(ctx, s, 0, 0, size, fill, col, 'display', shadow=k >= 1), min(1.0, k * 2))


# =====================================================================================================
# VERSE 1
# =====================================================================================================
A0 = L(0, (110, 90, 1000, 470), 0, 6, rows=[3, 3], enter='slam', accent={'quit', 'monday'})
B0 = L(0, (110, 650, 900, 320), 6, None, rows=2, enter='rise', fname='hand', accent={'dream'})

def quit_(ctx, t):
    bg(ctx, t)
    r = C.rnd(4)
    with C.bleed():                                           # speed lines and loose paper, right to left: he leaves FAST
        for i in range(26):
            y, sp, w = r.uniform(40, 1040), r.uniform(900, 2200), r.uniform(160, 520)
            C.rect(ctx, (r.uniform(0, 2600) - t * sp) % 2600 - 340, y, w, 8, C.alpha(S.soft, 0.5), 4)
        dx = C.out_cubic(C.lin(t, 0.0, 2.8)) * 760             # the office door falls behind
        C.rect(ctx, 1430 + dx, 300, 360, 830, S.col('desk'))
        C.rect(ctx, 1462 + dx, 340, 296, 790, S.col('night'))
        look.pill(ctx, 'EXIT', 1610 + dx, 236, 44, 'accent', 'ink', 'display')
        sheet = C.mixc(S.col('paper'), S.col('night'), 0.62)   # darker than the letters: paper passes behind the words
        for i in range(12):
            y0, sp, ph = r.uniform(80, 1000), r.uniform(500, 1100), r.uniform(0, 6)
            with C.at(ctx, (r.uniform(0, 2500) - t * sp) % 2500 - 280, y0 + 40 * C.wob(t, 0.4, ph), rot=ph + t * 2.2):
                look.block(ctx, lambda: ctx.rectangle(-45, -58, 90, 116), sheet, shadow_k=0.4)
    x = 1400 + 60 * C.out_cubic(C.lin(t, -0.5, 1.5))
    person(ctx, x, 1080, 1.55, 'founder', 'joy', t, hands=((-118, -60), (118, -60)), tilt=-0.06)
    with C.at(ctx, x, 1080 - 170, rot=0.03 * C.wob(t, 0.9)):   # the box of desk things
        flat(ctx, lambda: C.rrect(ctx, -34, -196, 26, 80, 10), 'secondary')
        flat(ctx, lambda: C.rrect(ctx, 20, -170, 60, 54, 8), 'accent')
        look.block(ctx, lambda: C.rrect(ctx, -150, -120, 300, 190, 10), 'paper', shadow_k=0.6)
        C.text_box(ctx, 'MY STUFF', -150, -120, 300, 190, 34, S.ink, 'hand')
    d = at('dream')
    for i, (sx, sy) in enumerate(((1180, 400), (1720, 300), (1690, 560))):
        sparkle(ctx, sx, sy, 46 - i * 8, C.lin(t, d + i * 0.12, d + 0.3 + i * 0.12))
    A0.draw(ctx, t); B0.draw(ctx, t)


A1 = L(1, (110, 55, 1700, 190), 0, 6, rows=1, enter='left', accent={'weekend'})
B1 = L(1, (1130, 270, 680, 230), 6, None, rows=2, enter='pop', accent={'ai', 'caffeine'})
CUPS = [(150, 0), (250, 0), (350, 0), (450, 0), (200, 1), (300, 1), (400, 1), (250, 2), (350, 2), (300, 3)]

def built(ctx, t):
    bg(ctx, t, 'night')
    k = C.lin(t, cut[1], cut[2])
    mins = int(C.mix(9 * 60, 47 * 60 + 59, k))                 # Saturday 09:00 to Sunday 23:59
    look.pill(ctx, f'    {mins // 60 % 24:02d}:{mins % 60:02d}', 330, 350, 54, 'ink', 'accent', 'mono')
    late = C.smooth(C.lin(C.mix(9 * 60, 48 * 60, k), 1380, 1500))   # the day fades over at midnight
    for day, a in (('SAT', 1 - late), ('SUN', late)):
        if a > 0:
            C.text(ctx, day, 330 - C.text_w('SAT 00:00', 54, 'mono') / 2, 377, 54, C.alpha(S.accent, a), 'mono', 'l')
    person(ctx, 800, 1130, 1.7, 'founder', [(0, 'happy'), (at('caffeine'), 'shock')], t, look_at=(0.8, 0.3),
           hands=((-70 + 10 * C.wob(t, 2.6), -150), (86 + 10 * C.wob(t, 2.6, 2.0), -150)))
    desk(ctx, 900)
    ai(ctx, 1380, 902, 1.5, 'happy', t, glow=T.pulse(t))
    for i, (cx, row) in enumerate(CUPS):                       # one more cup every other beat
        hit = cut[1] + 0.3 + i * 2 * BEAT
        kk = C.land(t, hit, 0.3, C.out_cubic)
        if kk > 0.01:
            C.group(ctx, lambda: cup(ctx, cx, 900 - row * 124 - (1 - kk) * 260, 0.92, t + i, steam=False), min(1.0, kk * 3))
    A1.draw(ctx, t); B1.draw(ctx, t)


A2 = L(2, (110, 55, 1700, 170), 0, 6, rows=1, enter='drop', accent={'dashboard', 'dashboards'})
B2 = L(2, (1090, 600, 720, 260), 6, None, rows=2, enter='right', accent={'ai'})

def nest(ctx, x, y, w, h, depth, seed=1):
    """a dashboard whose panels are dashboards"""
    flat(ctx, lambda: C.rrect(ctx, x, y, w, h, w * 0.03), 'paper' if depth % 2 == 0 else 'night')
    C.rect(ctx, x, y, w, h * 0.1, S.col(('soft', 'primary', 'secondary')[depth % 3]), w * 0.03)
    m, top = w * 0.04, h * 0.14
    cw, ch = (w - 3 * m) / 2, (h - top - 2 * m) / 2
    for i in range(4):
        px, py = x + m + (i % 2) * (cw + m), y + top + (i // 2) * (ch + m)
        if depth < 3 and (i == 0 or depth < 2):
            nest(ctx, px, py, cw, ch, depth + 1, seed * 4 + i)
        else:
            flat(ctx, lambda: C.rrect(ctx, px, py, cw, ch, cw * 0.05), 'night' if depth % 2 == 0 else 'paper')
            r = C.rnd(seed * 7 + i)
            for j in range(4):
                bh = ch * r.uniform(0.25, 0.8)
                C.rect(ctx, px + cw * (0.12 + j * 0.2), py + ch * 0.9 - bh, cw * 0.14, bh, S.col(('secondary', 'accent', 'primary', 'soft')[(i + j) % 4]))

def dash(ctx, t):
    bg(ctx, t)
    look.card(ctx, 110, 290, 900, 640, 'ink', tag='monitor')
    z = 1.0 + 4.6 * C.inout(C.lin(t, cut[2] - 0.5, cut[3] + 0.5)) ** 1.6     # falling into the dashboard in the dashboard
    with C.clip(ctx, lambda: C.rrect(ctx, 126, 306, 868, 608, 8)):
        with C.at(ctx, 126 + 868 * 0.17, 306 + 608 * 0.2, scale=z):
            nest(ctx, -868 * 0.17, -608 * 0.2, 868, 608, 0)
    a = at('AI', 2)
    size = C.fit_size(cast.PRODUCT, 640, 60, 'display')
    kk = C.land(t, at('and', 1, 13.0) + 0.1, 0.3)
    if kk > 0.01:
        with C.at(ctx, 1440, 430, scale=kk):
            cast.lockup(ctx, 0, 0, size, C.lin(t, a - 0.25, a))
    A2.draw(ctx, t); B2.draw(ctx, t)

CAM.punch(at('AI', 2), 0.04)


A3 = L(3, (130, 70, 620, 130), 0, 2, rows=1, enter='pop', fname='hand')
P3 = L(3, (180, 430, 760, 200), 2, 5, rows=[1, 2], enter='grow', style='plain', fill='ink', align='l')
B3 = L(3, (130, 790, 860, 240), 5, None, rows=2, enter='rise', accent={'fame'})

def posted(ctx, t):
    bg(ctx, t)
    pk = C.land(t, cut[3] + 0.5, 0.5, C.swell)
    if pk > 0.01:
        with C.at(ctx, 560, 480, scale=0.6 + 0.4 * pk):
            C.group(ctx, lambda: (post_card(ctx, -430, -250, 860, 500, likes='0', t=t, body=lambda *a: None), tape(ctx, 250, -250, 170)), C.smooth(pk))
    w = at('waited')
    fast = C.lin(t, w, w + 0.5)
    person(ctx, 1440, 1080, 1.6, 'founder', [(0, 'happy'), (w, 'neutral'), (at('fame'), 'worried')], t, look_at=(-1, -0.2), hands=((-60, -120), (70, -120)))
    with C.at(ctx, 1440, 1080 - 120 * 1.6 - 60):                # the phone he keeps checking
        look.block(ctx, lambda: C.rrect(ctx, -60, -100, 120, 200, 18), 'ink', shadow_k=0.5)
        flat(ctx, lambda: C.rrect(ctx, -50, -90, 100, 180, 12), 'secondary')
    with C.at(ctx, 1440, 210):                                 # the clock: its hands race once he starts to wait
        look.block(ctx, lambda: ctx.arc(0, 0, 130, 0, C.TAU), 'paper')
        for i in range(12):
            a = i * C.TAU / 12
            C.circle(ctx, 104 * math.sin(a), -104 * math.cos(a), 7, S.muted)
        turn = (t - cut[3]) * 0.3 + max(0.0, t - w) ** 2 * 3.2
        C.line(ctx, [(0, 0), (86 * math.sin(turn), -86 * math.cos(turn))], S.ink, 12)
        C.line(ctx, [(0, 0), (56 * math.sin(turn / 12 + 1), -56 * math.cos(turn / 12 + 1))], S.col('primary'), 14)
        C.circle(ctx, 0, 0, 14, S.ink)
        C.log_box(ctx, -130, -130, 260, 260, 'clock')
    A3.draw(ctx, t); P3.draw(ctx, t); B3.draw(ctx, t)


A4 = L(4, (110, 55, 1700, 190), 0, 5, rows=1, enter='slam', accent={'ten', 'thousand'})
B4 = L(4, (1010, 320, 800, 400), 5, None, rows=3, enter='pop', accent={'fire'})

def liked(ctx, t):
    bg(ctx, t)
    f0, fire = at('founders'), at('fire')
    r = C.rnd(9)
    with C.bleed():                                           # hearts rise from below, each one once
        for i in range(46):
            x, sp, t0, s = r.uniform(40, 1880), r.uniform(260, 520), cut[4] + r.uniform(0, 4.2), r.uniform(18, 46)
            if t > t0:
                heart(ctx, x + 30 * C.wob(t, 0.5, i), 1140 - (t - t0) * sp, s, ('primary', 'soft', 'paper')[i % 3], 0.3 * C.wob(t, 0.4, i))
    big_number(ctx, 130, 320, 800, 400, 'LIKES', '', 'primary')
    W.count(ctx, lambda u: 10000 * C.out_cubic(C.lin(u, at('Ten') - 0.2, at('liked') + 0.3)), t, 530, 626, C.fit_size('10,000', 720, 230, 'display'), 'primary')
    for i in range(9):                                        # the founders who liked it
        kk = C.out_back(C.lin(t, f0 + i * 0.07, f0 + 0.35 + i * 0.07))
        x = 150 + i * 203
        if kk > 0.01:
            with C.bleed():
                person(ctx, x, 1080 + (1 - kk) * 320, 0.5, 'founder', 'joy' if i % 2 else 'happy', t, seed=i)
            pop(ctx, x + 6, 800, C.lin(t, fire + i * 0.04, fire + 0.3 + i * 0.04), lambda i=i: flame(ctx, 0, 0, 0.7, t, i))
    A4.draw(ctx, t); B4.draw(ctx, t)


A5 = L(5, (110, 50, 1700, 180), 0, 9, rows=1, enter='left', accent={'sold', 'course'})
B5 = L(5, (110, 860, 1180, 170), 9, None, rows=1, enter='right', accent={'grow', 'hire'})
COURSES = ['10X YOUR MRR', 'GROWTH HACKS', 'FOUNDER MODE', 'HOW TO GROW', 'HOW TO HIRE', 'GO VIRAL IN 7 DAYS', 'SCALE FASTER', 'THE COURSE COURSE']
SOLD = [T.beat_near(at('sold') + i * 0.42) for i in range(8)]

def courses(ctx, t):
    bg(ctx, t)
    for i, title in enumerate(COURSES):
        x, y, w, h = 130 + (i % 4) * 424, 265 + (i // 4) * 285, 380, 260
        k = C.smooth(C.lin(t, SOLD[i] - 0.28, SOLD[i] + 0.28))  # each card turns over on a beat
        with C.at(ctx, x + w / 2, y + h / 2, sx=max(abs(1 - 2 * k), 0.02), sy=1.0):
            if k < 0.5:
                look.card(ctx, -w / 2, -h / 2, w, h, 'night', tag=None)
                with C.clip(ctx, lambda: C.rrect(ctx, -w / 2, -h / 2, w, h, S.radius)):
                    person(ctx, 0, h / 2 + 30, 0.58, 'founder', 'joy', t, seed=i)
            else:
                course(ctx, -w / 2, -h / 2, w, h, title, ('$499', '$999', '$1,499', '$2,000')[i % 4])
    n = sum(1 for s_ in SOLD if t >= s_)
    left = lambda j: max(12, 4000 - j * 499)
    W.stat(ctx, 1400, 835, 410, 200, 'my savings', '', 'paper')
    W.rolling(ctx, left(n), left(max(0, n - 1)), C.lin(t, SOLD[n - 1], SOLD[n - 1] + 0.25) if n else 1.0, 1605, 991, C.fit_size('$4,000', 310, 72, 'display'),
              C.mixc(S.ink, S.primary, C.smooth(C.lin(t, SOLD[0], SOLD[0] + 0.25))), prefix='$')
    A5.draw(ctx, t); B5.draw(ctx, t)


# =====================================================================================================
# CHORUS 1
# =====================================================================================================
A6 = L(6, (110, 150, 900, 480), 0, 4, rows=[2, 2], enter='slam', accent={'one'})
B6 = L(6, (110, 720, 900, 220), 4, None, rows=1, enter='pop', accent={'one'})
ONE = at('one user')

def one_card(ctx, t, hit, value='1', fill='paper', rot=0.0, col='primary'):
    """the counter. The card is there from the cut; the number slams onto it ON `hit`."""
    with C.at(ctx, 1460, 540, rot=rot):
        big_number(ctx, -330, -410, 660, 820, 'TOTAL USERS', '', col, fill=fill)
        k = C.lin(t, hit - 0.25, hit)
        if k > 0.01:
            with C.at(ctx, 0, 60, scale=(2.3 - 1.3 * C.out_cubic(k)) * (1 + 0.05 * C.spring(t, hit))):
                C.group(ctx, lambda: C.text_box(ctx, value, -330, -330, 660, 660, 470, S.col(col), 'display', pad=0.18), min(1.0, k * 2.5))

def one_a(ctx, t):
    bg(ctx, t)
    one_card(ctx, t, ONE)
    A6.draw(ctx, t); B6.draw(ctx, t)

CAM.punch(ONE, 0.06).shake(ONE, 0.8)


A7 = L(7, (900, 55, 910, 250), 0, 5, rows=2, enter='drop', accent={'pays'})
B7 = L(7, (900, 780, 910, 250), 5, None, rows=2, enter='rise', fname='hand', accent={'recipes'})

def receipt(ctx, x, y, w, h, t, note_k):
    look.card(ctx, x, y, w, h, 'paper', tag='receipt')
    C.text(ctx, 'RECEIPT', x + 44, y + 66, 26, S.muted, 'mono', 'l')
    C.text_box(ctx, f'{cast.PRODUCT} AI', x + 44, y + 84, w - 88, 70, 44, S.ink, 'display', 'l', pad=0.0)
    C.text(ctx, '$9.00 / month', x + 44, y + 214, 40, S.col('primary'), 'display', 'l')
    C.rect(ctx, x + 44, y + 246, w - 88, 4, S.muted)
    C.text(ctx, 'paid by: MOM', x + 44, y + 304, 30, S.ink, 'mono', 'l')
    if note_k > 0.01:
        C.group(ctx, lambda: C.text(ctx, 'note: for the recipes', x + 44, y + 376, 40, S.col('soft'), 'hand', 'l'), note_k)

def pays_a(ctx, t):
    bg(ctx, t)
    person(ctx, 430, 1080, 1.7, 'mom', [(0, 'happy'), (at('recipes'), 'joy')], t, look_at=(0.8, 0))
    k = C.out_cubic(C.lin(t, cut[7] - 0.15, at('pays') + 0.05))    # already on its way in at the cut
    with C.at(ctx, 960 + (1 - k) * 1100, 320, rot=-0.02):
        receipt(ctx, 0, 0, 800, 430, t, C.lin(t, at('thinks'), at('thinks') + 0.4))
    A7.draw(ctx, t); B7.draw(ctx, t)


A8 = L(8, (110, 50, 1700, 260), rows=2, enter='grow', accent={'waitlist', 'podcast', 'hoodie'})

def mic(ctx, x, y, s=1.0):
    with C.at(ctx, x, y, scale=s):
        C.line(ctx, [(0, 20), (0, 150)], S.muted, 14)
        C.rect(ctx, -70, 150, 140, 18, S.muted, 9)
        look.ink(ctx, lambda: ctx.arc(0, -10, 78, 0.15 * math.pi, 0.85 * math.pi), lw=12, col=S.muted)
        look.block(ctx, lambda: C.rrect(ctx, -52, -150, 104, 190, 52), 'soft', shadow_k=0.5)
        for i in range(3):
            C.rect(ctx, -30, -112 + i * 34, 60, 10, S.col('ink'), 5)

def stuff_a(ctx, t):
    bg(ctx, t)
    items = (('WAITLIST', '0 people', at('waitlist')), ('PODCAST', '0 listeners', at('podcast')), ('HOODIE', 'sold: 1 (to me)', at('hoodie')))
    for i, (name, sub, hit) in enumerate(items):
        x = 130 + i * 580
        def card(i=i, name=name, sub=sub):
            look.card(ctx, -250, -310, 500, 620, 'paper', tag=name)
            if i == 0:
                for j in range(4):
                    C.text(ctx, f'{j + 1}.', -190, -190 + j * 76, 36, S.muted, 'mono', 'l')
                    C.rect(ctx, -120, -196 + j * 76, 300, 8, C.alpha(S.muted, 0.5), 4)
            elif i == 1:
                mic(ctx, 0, -110, 1.05)
            else:
                with C.clip(ctx, lambda: ctx.rectangle(-240, -300, 480, 410)):
                    person(ctx, 0, 150, 1.0, 'founder', 'proud', t, logo=True)
            C.text_box(ctx, name, -250, 120, 500, 90, 46, S.ink, 'display')
            look.pill(ctx, sub, 0, 248, 28, 'accent', 'ink', 'text', shadow=False)
        pop(ctx, x + 250, 660, C.lin(t, hit - 0.35, hit + 0.25), card, rot=(-0.03, 0.02, -0.02)[i], curve=C.swell)
    A8.draw(ctx, t)


A9 = L(9, (110, 250, 480, 520), 0, 4, rows=[2, 1, 1], enter='left', accent={'one'})
B9 = L(9, (1330, 250, 480, 520), 4, None, rows=[2, 1, 1], enter='right', accent={'mom'})
MOM1 = at('mom')

def mom_a1(ctx, t):
    bg(ctx, t)
    with C.bleed():
        look.block(ctx, lambda: C.rrect(ctx, 630, 110, 660, 1100, 330), 'night')
    hi = C.out_back(C.lin(t, MOM1 - 0.15, MOM1 + 0.25))        # she lifts her hand and waves
    person(ctx, 960, 1080, 1.95, 'mom', [(0, 'happy'), (MOM1, 'joy')], t, hands=((C.mix(128, 160, hi) + 14 * hi * C.wob(t, 1.1), C.mix(60, -345, hi)),) if hi > 0 else ())
    look.pill(ctx, 'USER #1', 960, 960, 40, 'accent', 'ink', 'display')
    for i, (hx, hy, hs) in enumerate(((640, 250, 34), (1300, 200, 46), (700, 640, 26), (1260, 700, 30))):
        pop(ctx, hx, hy, C.lin(t, MOM1 + i * 0.08, MOM1 + 0.3 + i * 0.08), lambda hs=hs: heart(ctx, 0, 0, hs))
    A9.draw(ctx, t); B9.draw(ctx, t)

CAM.punch(MOM1, 0.04)


A10 = L(10, (110, 60, 860, 320), 0, 4, rows=[2, 2], enter='drop', accent={'one'})
B10 = L(10, (990, 870, 820, 170), 4, None, rows=1, enter='slam', accent={'mom'})
MOM2 = at('mom', 2)

def mom_a2(ctx, t):
    bg(ctx, t)
    person(ctx, 400, 1080, 1.5, 'founder', [(0, 'happy'), (MOM2, 'proud')], t, look_at=(1, -0.3), hands=((230, -250),))
    cx, cy, r = 1400, 520, 290
    k = C.inout(C.lin(t, at('one', 1, 48.0) - 0.2, at('user', 1, 49.0) + 0.6))       # the pie fills up: it is all one slice
    look.block(ctx, lambda: ctx.arc(cx, cy, r, 0, C.TAU), 'night')
    if k > 0.005:
        flat(ctx, lambda: (ctx.move_to(cx, cy), ctx.arc(cx, cy, r, -math.pi / 2, -math.pi / 2 + C.TAU * k), ctx.close_path()), 'secondary')
    C.log_box(ctx, cx - r, cy - r, 2 * r, 2 * r, 'pie')
    look.pill(ctx, 'OUR USERS, BY PERSON', cx, cy - r - 62, 30, 'ink', 'paper', 'mono')
    mk = C.land(t, MOM2, 0.3)
    if mk > 0.01:
        with C.at(ctx, cx, cy, scale=mk):
            avatar(ctx, 0, 0, 170, 'mom', 'joy', t, 'secondary')
    pop(ctx, cx + 200, cy - 215, C.lin(t, at('user', 1, 49.0) + 0.5, at('user', 1, 49.0) + 0.8), lambda: look.pill(ctx, 'MOM: 100%', 0, 0, 36, 'accent', 'ink', 'display'), rot=0.08)
    sk = C.lin(t, 52.7, 53.0)
    if sk > 0.01:                                             # the song breathes here; Mom does not
        with C.at(ctx, cx - 225, cy + 30, scale=C.out_back(sk)):
            look.bubble(ctx, -330, -140, 400, 110, 'paper', 'br', r=55, tag='nice')
            C.text_box(ctx, "that's nice, dear", -330, -140, 400, 110, 34, S.ink, 'hand')
    A10.draw(ctx, t); B10.draw(ctx, t)


# =====================================================================================================
# VERSE 2
# =====================================================================================================
A11 = L(11, (110, 55, 1000, 240), 0, 5, rows=2, enter='right', accent={'ai'})
B11 = L(11, (110, 335, 720, 270), 5, None, rows=2, enter='pop', accent={'never'})

def cofounder(ctx, t):
    bg(ctx, t, 'night')
    with C.bleed():
        person(ctx, 420, 1250, 1.45, 'founder', 'sleepy', t, tilt=0.32)
    for i in range(3):                                        # he sleeps
        ph = (t * 0.45 + i / 3) % 1.0
        C.group(ctx, lambda: C.text(ctx, 'z', 610 + ph * 150 + 12 * C.wob(t, 0.6, i), 800 - ph * 130, 30 + ph * 34, S.paper, 'hand'), math.sin(math.pi * ph))
    desk(ctx, 850)
    nv = at('never')
    mins = int(187 + 232 * C.inout(C.lin(t, nv, at('eats') + 0.4)))                    # 03:07 to 06:59: the clock runs, it does not blink
    look.pill(ctx, f'{mins // 60:02d}:{mins % 60:02d} AM', 1560, 250, 46, 'ink', 'accent', 'mono')
    ai(ctx, 1340, 852, 2.0, 'awake', t, glow=T.pulse(t))
    e = at('eats')
    def pizza():
        look.block(ctx, lambda: C.oval(ctx, 0, 0, 120, 30), 'paper', shadow_k=0.5)
        flat(ctx, lambda: C.poly(ctx, [(-70, -6), (70, -6), (0, -96)]), 'accent')
        for px, py in ((-20, -26), (22, -30), (2, -58)):
            C.circle(ctx, px, py, 11, S.col('primary'))
        look.pill(ctx, 'UNTOUCHED', 0, 62, 22, 'primary', 'paper', 'mono', shadow=False)
    pop(ctx, 880, 850, C.lin(t, e - 0.1, e + 0.2), pizza)
    A11.draw(ctx, t); B11.draw(ctx, t)


A12 = L(12, (110, 50, 900, 210), 0, 8, rows=2, enter='left', accent={'back', 'end'})
B12 = L(12, (1060, 50, 750, 210), 8, None, rows=2, enter='pop', accent={'motivational'})
TWEETS = ('Rise. Grind. Ship.', 'Sleep is a feature request.', 'Failure is just pre-success.', 'Be the dashboard you wish to see.')

def wrote(ctx, t):
    bg(ctx, t)
    bx, by, bw, bh = W.window(ctx, 110, 300, 880, 690, 'backend.py', fill='night', bar='soft')
    r = C.rnd(21)
    shown = C.lin(t, cut[12], at('me', 1, 60.0) + 0.4) * 15            # the code writes itself, line after line
    for j in range(15):
        ind = r.choice((0, 1, 1, 2, 2, 3))
        x = bx + 40 + ind * 44
        segs = [(r.uniform(50, 190), r.choice(('secondary', 'primary', 'accent', 'paper', 'muted'))) for _ in range(r.randint(2, 4))]
        part = C.clamp(shown - j)
        if part <= 0:
            continue
        total = sum(w for w, _ in segs) + 14 * (len(segs) - 1)
        with C.clip(ctx, lambda: ctx.rectangle(x, by, total * part + 2, bh)):
            for w, col in segs:
                C.rect(ctx, x, by + 30 + j * 40, w, 18, S.col(col), 9); x += w + 14
        if part < 1:
            C.rect(ctx, bx + 40 + ind * 44 + total * part + 6, by + 24 + j * 40, 14, 30, S.col('secondary'))
    hits = (at('all', 1, 60.0), at('my', 1, 62.0) + 0.3, at('motivational') + 0.4, at('tweets'))
    for i, (msg, hit) in enumerate(zip(TWEETS, hits)):
        k = C.land(t, hit, 0.3)
        if k > 0.01:
            with C.at(ctx, 1440, 375 + i * 172, scale=k, rot=(-0.02, 0.015, -0.01, 0.02)[i]):
                look.card(ctx, -370, -72, 740, 144, 'paper', tag=msg)
                avatar(ctx, -300, 0, 46, 'founder', 'proud', t)
                C.text_box(ctx, msg, -240, -72, 600, 144, 34, S.ink, 'text', 'l', pad=0.3)
    A12.draw(ctx, t); B12.draw(ctx, t)


A13 = L(13, (110, 55, 900, 150), 0, 5, rows=1, enter='pop')
Q13 = L(13, (560, 270, 590, 260), 5, 8, rows=[2, 1], enter='grow', style='plain', fill='ink', fname='hand', accent={'customer?'}, accent_fill='primary')
C13 = L(13, (660, 620, 470, 280), 8, None, rows=3, enter='drop', accent={'quite'})

def asked(ctx, t):
    bg(ctx, t, 'night')
    q, th = at("Who's"), at('It thought')
    person(ctx, 400, 1080, 1.5, 'founder', [(0, 'happy'), (th, 'neutral')], t, look_at=(1, 0), talk=0.7 * max(0.0, C.wob(t, 3.1)) if q < t < th - 0.6 else 0.0)
    k = C.lin(t, q - 0.5, q)
    if k > 0.01:
        size, a = bubble_in(k)
        with C.at(ctx, 540, 560, **size):
            C.group(ctx, lambda: look.bubble(ctx, 0, -310, 630, 300, 'paper', 'bl', r=60, tag='question'), a)
    ai(ctx, 1480, 940, 1.7, [(0, 'neutral'), (th, 'thinking')], t)
    if t >= th:
        pk = C.lin(t, th, th + 0.3)
        C.group(ctx, lambda: (W.progress(ctx, 1240, 962, 480, 28, 0.02 + 0.07 * C.lin(t, th, cut[14]), 'secondary', 'paper'),
                              C.text(ctx, f'THINKING... {int(2 + 7 * C.lin(t, th, cut[14]))}%', 1480, 1030, 22, S.paper, 'mono')), pk)
    w = at('quite')
    pop(ctx, 1520, 360, C.lin(t, w, w + 0.3), lambda: look.pill(ctx, '2 HOURS LATER', 0, 0, 38, 'accent', 'ink', 'display'), rot=-0.04)
    A13.draw(ctx, t); Q13.draw(ctx, t); C13.draw(ctx, t)


A14 = L(14, (110, 50, 1700, 150), 0, 9, rows=1, enter='grow', accent={'one', 'dot'})
B14 = L(14, (110, 890, 1700, 150), 9, None, rows=1, enter='left', accent={"mom's", 'smile'})

def chart(ctx, t):
    bg(ctx, t)
    look.card(ctx, 150, 250, 860, 590, 'paper', tag='chart')
    ox, oy = 250, 750
    k = C.inout(C.lin(t, at('drew'), at('chart') + 0.5))       # the axes are drawn, not shown
    C.line(ctx, [(ox, oy), (ox + 680 * k, oy)], S.ink, 10)
    C.line(ctx, [(ox, oy), (ox, oy - 420 * k)], S.ink, 10)
    C.group(ctx, lambda: (C.text(ctx, 'USERS', ox + 680, oy + 52, 24, S.muted, 'mono', 'r'), C.text(ctx, 'LOVE', ox - 10, oy - 440, 24, S.muted, 'mono', 'l')), k)
    d = at('dot')
    dx, dy = 640, 520
    dk = C.lin(t, d - 0.45, d)
    if dk > 0.01:                                             # the one dot falls in from above the picture and lands on its word
        yy = dy - (1 - dk * dk) * 620
        sq = 0.3 * C.spring(t, d, 3.0, 7.0)
        with C.at(ctx, dx, yy, sx=1 + sq, sy=1 - sq):
            look.block(ctx, lambda: ctx.arc(0, 0, 30, 0, C.TAU), 'primary', shadow_k=0.5)
    lz = at('and the dot')
    lk = C.land(t, at('dot', 2), 0.35)
    if lk > 0.01:                                             # a magnifying glass over the dot
        lx, ly, lr = 1420, 540, 250
        C.group(ctx, lambda: (C.line(ctx, [(dx, dy - 30), (lx - 60, ly - lr + 6)], C.alpha(S.paper, 0.6), 5), C.line(ctx, [(dx, dy + 30), (lx - 60, ly + lr - 6)], C.alpha(S.paper, 0.6), 5)), lk)
        with C.at(ctx, lx, ly, scale=lk):
            look.block(ctx, lambda: ctx.arc(0, 0, lr + 16, 0, C.TAU), 'paper')
            flat(ctx, lambda: ctx.arc(0, 0, lr, 0, C.TAU), 'night')
            C.log_box(ctx, -lr - 16, -lr - 16, 2 * lr + 32, 2 * lr + 32, 'lens')
            sm = C.lin(t, at("mom's") - 0.1, at("mom's") + 0.25)
            flat(ctx, lambda: ctx.arc(0, -150, 60, 0, C.TAU), C.mixc(S.col('primary'), S.muted, sm))      # it grows her bun
            flat(ctx, lambda: ctx.arc(0, 10, 170, 0, C.TAU), 'primary')
            if sm > 0.01:
                def her():
                    faces.acting(ctx, 0, 16, 170, [(0, 'happy'), (at('smile'), 'joy')], t, seed=3)
                    for sx in (-1, 1):
                        look.ink(ctx, lambda sx=sx: ctx.arc(sx * 62, -2, 46, 0, C.TAU), lw=9)
                    C.line(ctx, [(-16, -6), (16, -6)], S.ink, 9)
                C.group(ctx, her, sm)
    A14.draw(ctx, t); B14.draw(ctx, t)


A15 = L(15, (330, 110, 640, 280), 0, 5, rows=[2, 2, 1], enter='pop', style='plain', fill='ink', accent={'pre-revenue'}, accent_fill='primary')
B15 = L(15, (1062, 403, 720, 214), 5, None, rows=[2, 2, 1], enter='slam', style='plain', fill='ink', accent={'pre-user'}, accent_fill='primary')

def pre(ctx, t):
    bg(ctx, t, 'night')
    a, b = at('I said'), at('it said')
    person(ctx, 380, 1080, 1.45, 'founder', [(0, 'proud'), (b, 'worried'), (at('pre-user'), 'shock')], t, look_at=(1, 0.2), talk=0.7 * max(0.0, C.wob(t, 3.0)) if a < t < b - 0.3 else 0.0)
    ai(ctx, 1500, 1000, 1.5, [(0, 'neutral'), (b, 'deadpan')], t)
    k = C.lin(t, a - 0.5, a)
    if k > 0.01:
        size, al = bubble_in(k)
        with C.at(ctx, 300, 430, **size):
            C.group(ctx, lambda: look.bubble(ctx, 0, -340, 700, 330, 'paper', 'bl', r=60, tag='said'), al)
    k = C.lin(t, b - 0.5, b)
    if k > 0.01:
        size, al = bubble_in(k)
        with C.at(ctx, 1812, 640, **size):
            C.group(ctx, lambda: look.bubble(ctx, -780, -254, 780, 254, 'paper', 'br', r=60, tag='no'), al)
    A15.draw(ctx, t); B15.draw(ctx, t)


A16 = L(16, (110, 55, 1300, 160), 0, 6, rows=1, enter='left', accent={'mom'})
B16 = L(16, (580, 500, 960, 250), 6, None, rows=2, enter='pop', style='plain', fill='ink', fname='hand', upper=False, align='l')

def comment(ctx, t):
    bg(ctx, t)
    k = C.land(t, cut[16] + 0.7, 0.7, C.swell)
    if k > 0.01:
        with C.at(ctx, 960, 560, scale=0.7 + 0.3 * k):
            def card():
                look.card(ctx, -700, -270, 1400, 540, 'paper', tag='comment')
                tape(ctx, 0, -270, 190)
                avatar(ctx, -545, -90, 120, 'mom', 'happy', t)
                C.text(ctx, 'Mom', -390, -150, 52, S.ink, 'display', 'l')
                C.text(ctx, 'commented just now', -388, -100, 26, S.muted, 'text-medium', 'l')
                heart(ctx, -640, 215, 20)
                C.text(ctx, '1 like (also Mom)', -604, 228, 26, S.muted, 'text', 'l')
            C.group(ctx, card, C.smooth(k))
    person(ctx, 1700, 1080, 0.9, 'founder', [(0, 'worried'), (at('computer'), 'deadpan')], t, look_at=(-1, -0.4))
    A16.draw(ctx, t); B16.draw(ctx, t)


# =====================================================================================================
# CHORUS 2
# =====================================================================================================
A17 = L(17, (110, 55, 1700, 190), 0, 4, rows=1, enter='slam', accent={'one'})
B17 = L(17, (1010, 760, 800, 240), 4, None, rows=1, enter='pop', accent={'one'})

def one_b(ctx, t):
    bg(ctx, t)
    hit = at('one user', 1, cut[17])
    look.pill(ctx, 'USERS, ALL TIME', 960, 330, 34, 'ink', 'paper', 'mono')
    for i, d in enumerate('0000001'):                         # an odometer that has turned once
        x = 235 + i * 210
        k = C.land(t, cut[17] + 0.25 + i * 0.06, 0.3, C.out_cubic)
        last = i == 6
        with C.clip(ctx, lambda: C.rrect(ctx, x, 400, 190, 280, 16)):
            C.rect(ctx, x, 400, 190, 280, S.col('paper' if last else 'night'))
            roll = (1 - C.out_cubic(C.lin(t, hit - 0.3, hit))) if last else (1 - k)
            C.text_box(ctx, '0' if last else d, x, 400 - 280 * (1 - roll) if last else 400 - 280 * roll, 190, 280, 150, S.muted, 'display')
            if last:
                C.text_box(ctx, '1', x, 400 + 280 * roll, 190, 280, 150, S.col('primary'), 'display')
    C.log_box(ctx, 235, 400, 1450, 280, 'odometer')
    ai(ctx, 480, 1010, 1.05, 'deadpan', t)
    A17.draw(ctx, t); B17.draw(ctx, t)


A18 = L(18, (110, 50, 1060, 190), 0, 5, rows=1, enter='right', accent={'every', 'month'})
B18 = L(18, (1030, 215, 780, 200), 5, None, rows=2, enter='rise', fname='hand', accent={'recipes'})

def pays_b(ctx, t):
    bg(ctx, t)
    look.card(ctx, 110, 300, 820, 680, 'paper', tag='income')
    C.text(ctx, 'INCOME', 160, 372, 34, S.muted, 'mono', 'l')
    for i, m in enumerate(('JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN')):
        hit = T.beat_near(cut[18] + 0.35 + i * BEAT * 1.5)
        k = C.land(t, hit, 0.3, C.out_cubic)
        if k > 0.01:
            y = 420 + i * 90
            def row(m=m, y=y):
                C.rect(ctx, 150, y, 740, 74, S.col('bg' if False else 'paper'))
                C.text(ctx, m, 170, y + 52, 34, S.ink, 'mono', 'l')
                C.text(ctx, 'MOM', 330, y + 52, 34, S.ink, 'display', 'l')
                C.text(ctx, '"recipes"', 470, y + 52, 28, S.col('soft'), 'hand', 'l')
                C.text(ctx, '+$9.00', 880, y + 52, 34, S.col('primary'), 'display', 'r')
            with C.at(ctx, (1 - k) * -60, 0):
                C.group(ctx, row, min(1.0, k * 2))
    person(ctx, 1430, 1080, 1.35, 'mom', [(0, 'happy'), (at('recipes', 2), 'joy')], t, look_at=(-0.8, 0.2), hands=((-190, -120),))
    A18.draw(ctx, t); B18.draw(ctx, t)


A19 = L(19, (110, 70, 900, 560), rows=[4, 3, 3, 4], enter='drop', accent={'waitlist', 'podcast', 'hoodie'})

def stuff_b(ctx, t):
    bg(ctx, t)
    hits = (at('waitlist', 2), at('podcast', 2), at('hoodie', 2))
    person(ctx, 1400, 1080, 1.9, 'founder', 'proud', t, logo=True, hands=((-200, -150),))
    pop(ctx, 1400 - 200 * 1.9, 1080 - 150 * 1.9 - 120, C.lin(t, hits[1] - 0.05, hits[1] + 0.25), lambda: mic(ctx, 0, 0, 0.9))
    for i, (lab, val) in enumerate((('on the waitlist', '0'), ('podcast listeners', '0'), ('hoodies sold', '1'))):
        pop(ctx, 245 + i * 285, 850, C.lin(t, hits[i] - 0.05, hits[i] + 0.25), lambda lab=lab, val=val: W.stat(ctx, -135, -130, 270, 260, lab, val, 'paper', 'primary'), rot=(-0.03, 0.02, -0.02)[i])
    A19.draw(ctx, t)


A20 = L(20, (110, 50, 1700, 170), 0, 4, rows=1, enter='pop', accent={'one'})
B20 = L(20, (1160, 330, 650, 520), 4, None, rows=[2, 1, 1], enter='slam', accent={'mom'})

def mom_b1(ctx, t):
    bg(ctx, t)
    look.card(ctx, 110, 270, 960, 700, 'paper', tag='board')
    C.text(ctx, 'TOP USERS THIS WEEK', 170, 350, 36, S.muted, 'mono', 'l')
    hit, m = at('one user', 1, cut[20]), at('mom', 1, cut[20])
    for i in range(3):
        y = 400 + i * 180
        C.rect(ctx, 150, y, 880, 150, C.alpha(S.muted, 0.16), 14)
        C.text(ctx, f'{i + 1}', 200, y + 104, 64, S.muted if i else S.col('primary'), 'display', 'l')
        if i:
            C.rect(ctx, 320, y + 66, 380, 16, C.alpha(S.muted, 0.4), 8)
            C.text(ctx, 'nobody yet', 990, y + 88, 26, S.muted, 'mono', 'r')
    k = C.land(t, hit, 0.3)
    if k > 0.01:
        with C.at(ctx, 420, 475, scale=k):
            avatar(ctx, 0, 0, 62, 'mom', [(0, 'happy'), (m, 'joy')], t)
        C.group(ctx, lambda: C.text(ctx, 'MOM', 520, 504, 64, S.ink, 'display', 'l'), min(1.0, k * 2))
    ck = C.lin(t, m - 0.3, m)
    if ck > 0.01:                                             # her crown comes down on the word
        with C.at(ctx, 420, 395 - (1 - C.out_cubic(ck)) * 300, rot=-0.12):
            look.block(ctx, lambda: C.poly(ctx, [(-50, 20), (-58, -36), (-26, -8), (0, -48), (26, -8), (58, -36), (50, 20)]), 'accent', shadow_k=0.5)
    A20.draw(ctx, t); B20.draw(ctx, t)


A21 = L(21, (110, 50, 1700, 180), 0, 4, rows=1, enter='drop', accent={'one'})
B21 = L(21, (110, 300, 300, 560), 4, None, rows=4, enter='left', accent={'mom'})

def mom_b2(ctx, t):
    bg(ctx, t)
    m = at('mom', 1, cut[21])
    person(ctx, 760, 1080, 1.6, 'founder', [(0, 'happy'), (m, 'proud')], t, look_at=(0.6, 0))
    pat = 26 * C.wob(t, 0.9)
    person(ctx, 1370, 1080, 1.6, 'mom', [(0, 'happy'), (m, 'joy')], t, look_at=(-1, 0), hands=((-322 + pat, -424),))            # on his hood, clear of his face
    k = C.land(t, m, 0.3)
    if k > 0.01:
        with C.at(ctx, 1060, 330, scale=k * (1 + 0.06 * C.spring(t, m))):
            look.block(ctx, lambda: C.heart_path(ctx, 0, 0, 90), 'primary', shadow=False)
    pop(ctx, 1370, 985, C.lin(t, m + 0.4, m + 0.7), lambda: look.pill(ctx, 'USER #1', 0, 0, 34, 'accent', 'ink', 'display'))
    A21.draw(ctx, t); B21.draw(ctx, t)


# =====================================================================================================
# BRIDGE
# =====================================================================================================
A22 = L(22, (110, 55, 1700, 180), 0, 6, rows=1, enter='left', accent={'tuesday'})
B22 = L(22, (110, 850, 1700, 180), 6, None, rows=1, enter='right', accent={'every', 'night'})
DAYS = ('MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN')
TUE = at('Tuesday')
AGAIN = [T.beat_near(at('launched', 2) + i * BEAT) for i in range(6)]

def launched(ctx, t):
    bg(ctx, t, 'night')
    n = 0
    for i, d in enumerate(DAYS):
        x = 130 + i * 240
        look.card(ctx, x, 330, 220, 330, 'paper', tag=d)
        C.rect(ctx, x, 330, 220, 70, S.col('primary' if i == 1 else 'soft'), S.radius)
        C.rect(ctx, x, 370, 220, 30, S.col('primary' if i == 1 else 'soft'))
        C.text_box(ctx, d, x, 330, 220, 70, 30, S.paper, 'display')
        hit = TUE if i == 1 else AGAIN[(i - 2) % 7 if i > 1 else 5]
        n += t >= hit
        stamp(ctx, 'LAUNCH', x + 110, 540, 30, hit, t, rot=(-0.2, -0.12, 0.1, -0.16, 0.14, -0.08, 0.18)[i], fill='accent', col='ink')
    look.pill(ctx, f'LAUNCHES: {n}    NEW USERS: 0', 960, 750, 36, 'ink', 'paper', 'mono')
    A22.draw(ctx, t); B22.draw(ctx, t)

CAM.shake(TUE, 0.5)


A23 = L(23, (110, 55, 1000, 190), 0, 4, rows=1, enter='slam', accent={'pivoted'})
B23 = L(23, (110, 880, 1700, 150), 4, None, rows=1, enter='pop', accent={'right?'})

def pivot(ctx, t):
    bg(ctx, t)
    look.card(ctx, 110, 290, 820, 540, 'paper', tag='slide')
    C.text(ctx, 'OUR STRATEGY', 170, 366, 30, S.muted, 'mono', 'l')
    w = C.text(ctx, 'DASHBOARDS', 170, 480, 64, S.muted, 'display', 'l')
    C.rect(ctx, 160, 444, (w + 20) * C.inout(C.lin(t, at('pivoted'), at('pivoted') + 0.5)), 12, S.col('primary'), 6)
    a1, a2, a3 = at('agents'), at('agents', 2), at('agents', 3)
    C.group(ctx, lambda: C.text(ctx, 'AGENTS', 170, 600, 64, S.ink, 'display', 'l'), C.lin(t, a1 - 0.05, a1 + 0.2))
    C.group(ctx, lambda: C.text_box(ctx, 'AGENTS FOR AGENTS', 170, 670, 700, 90, 50, S.col('primary'), 'display', 'l', pad=0.0), C.lin(t, a2 - 0.05, a2 + 0.2))
    for i, (x, y, r, hit) in enumerate(((1330, 520, 170, a1), (1580, 700, 86, a2), (1700, 800, 44, a3), (1762, 850, 22, a3 + 0.2))):
        pop(ctx, x, y, C.lin(t, hit - 0.05, hit + 0.25), lambda r=r, i=i: agent(ctx, 0, 0, r, t, ('soft', 'secondary', 'primary', 'accent')[i], i))
    A23.draw(ctx, t); B23.draw(ctx, t)


A24 = L(24, (110, 50, 1150, 180), 0, 6, rows=1, enter='drop', accent={'signups'})
B24 = L(24, (110, 880, 1700, 150), 6, None, rows=1, enter='left', accent={'bots', 'seo'})
BOTS = ('seo_wizard_9000', 'backlinks4u.bot', 'RankMaster3000', 'xX_SEO_Xx')

def bots(ctx, t):
    bg(ctx, t, 'night')
    look.card(ctx, 300, 270, 1320, 570, 'paper', tag='signups')
    C.text(ctx, 'NEW SIGNUPS', 360, 346, 32, S.muted, 'mono', 'l')
    hits = (at('signups'), at('got', 1, 119.0), at('bots'), at('sell'))
    for i, (name, hit) in enumerate(zip(BOTS, hits)):
        k = C.land(t, hit, 0.3, C.out_cubic)
        if k <= 0.01:
            continue
        y = 380 + i * 112
        def row(i=i, name=name, y=y):
            C.rect(ctx, 340, y, 1240, 96, C.alpha(S.muted, 0.16), 14)
            agent(ctx, 400, y + 54, 30, t, ('soft', 'secondary', 'primary', 'accent')[i], i)
            C.text(ctx, name, 470, y + 64, 34, S.ink, 'mono', 'l')
            look.pill(ctx, 'want to buy some SEO?', 1330, y + 48, 26, 'accent', 'ink', 'text', shadow=False)
        with C.at(ctx, (1 - k) * 90, 0):
            C.group(ctx, row, min(1.0, k * 2))
    A24.draw(ctx, t); B24.draw(ctx, t)


A25 = L(25, (110, 60, 560, 130), 0, 2, rows=1, enter='pop', fname='hand')
P25 = L(25, (170, 440, 720, 240), 2, 6, rows=[2, 2], enter='slam', style='plain', fill='ink')
C25 = L(25, (1010, 60, 800, 130), 6, 10, rows=1, enter='right')
N25 = L(25, (1130, 255, 560, 240), 10, None, rows=1, enter='grow', style='plain', fill='ink', accent={'no'}, accent_fill='primary')
BRO = at('Bro')

def back(ctx, t):
    bg(ctx, t)
    pk = C.land(t, cut[25] + 0.6, 0.6, C.swell)
    if pk > 0.01:
        lk = C.lin(t, at('back', 1, cut[25]) + 0.3, at('back', 1, cut[25]) + 0.6)
        with C.at(ctx, 530, 530, scale=0.6 + 0.4 * pk):
            C.group(ctx, lambda: (post_card(ctx, -420, -290, 840, 580, likes=('0', '1 (Mom)', lk), t=t, expr='joy', liked=lk, body=lambda *a: None), tape(ctx, 0, -290, 170)), C.smooth(pk))
    ai(ctx, 1430, 1000, 1.7, [(0, 'neutral'), (BRO, 'deadpan')], t)
    k = C.lin(t, BRO - 0.5, BRO)
    if k > 0.01:
        size, a = bubble_in(k)
        with C.at(ctx, 1760, 550, **size):
            C.group(ctx, lambda: look.bubble(ctx, -700, -320, 700, 300, 'paper', 'br', r=70, tag='bro'), a)
    A25.draw(ctx, t); P25.draw(ctx, t); C25.draw(ctx, t); N25.draw(ctx, t)

CAM.punch(BRO, 0.03)


# ---------- the instrumental break: one night, one notification ----------
BUZZ = T.bar_near(135.9)

def night(ctx, t):
    k = C.lin(t, INST, cut[26])
    dawn = C.smooth(C.lin(k, 0.35, 1.0))
    bg(ctx, t, C.mixc(S.col('night'), S.col('soft'), 0.25 * dawn))
    wx, wy, ww, wh = 150, 120, 640, 500                       # the window: the moon goes down, the sun comes up
    look.card(ctx, wx - 16, wy - 16, ww + 32, wh + 32, 'paper', tag='window')
    with C.clip(ctx, lambda: C.rrect(ctx, wx, wy, ww, wh, 8)):
        C.rect(ctx, wx, wy, ww, wh, C.mixc(C.mixc(S.col('bg'), S.col('soft'), dawn * 0.8), S.col('primary'), max(0.0, dawn - 0.5)))
        r = C.rnd(2)
        for i in range(22):
            C.circle(ctx, wx + r.uniform(0, ww), wy + r.uniform(0, wh * 0.7), r.uniform(2, 5), C.alpha(S.paper, (1 - dawn) * (0.5 + 0.5 * C.wob(t, 0.3, i))))
        C.circle(ctx, wx + 470 - k * 360, wy + 120 + k * k * 520, 56, S.paper)
        C.circle(ctx, wx + 180 + k * 200, wy + wh + 130 - dawn * 330, 90, S.accent)
        C.rect(ctx, wx + ww / 2 - 6, wy, 12, wh, S.paper); C.rect(ctx, wx, wy + wh / 2 - 6, ww, 12, S.paper)
    big_number(ctx, 1250, 90, 500, 350, 'TOTAL USERS', '1')
    wake = C.inout(C.lin(t, BUZZ + 0.3, BUZZ + 0.8))
    with C.bleed():
        person(ctx, 800, 1120, 1.45, 'founder', [(0, 'sleepy'), (BUZZ + 0.55, 'shock')], t, tilt=0.32 * (1 - wake), look_at=(1, -0.6))
    for i in range(3):
        ph = (t * 0.45 + i / 3) % 1.0
        C.group(ctx, lambda: C.text(ctx, 'z', 1020 + ph * 90, 650 - ph * 150, 30 + ph * 34, S.paper, 'hand'), math.sin(math.pi * ph) * (1 - wake))
    desk(ctx, 850)
    ai(ctx, 1500, 852, 1.3, [(0, 'neutral'), (BUZZ, 'alarm')], t, glow=C.smooth(C.lin(t, BUZZ, BUZZ + 0.25)))
    cup(ctx, 1160, 850, 0.9, t, steam=False)
    W.toast(ctx, 'NEW SIGNUP!', 1025, 330, 44, 'accent', 'ink', 'primary', C.lin(t, BUZZ, BUZZ + 0.35))

CAM.key(INST, 1.0).key(BUZZ, 1.0).key(cut[26] - 0.02, 1.05, 1000, 580)


# =====================================================================================================
# LAST CHORUS
# =====================================================================================================
A26 = L(26, (110, 150, 900, 480), 0, 4, rows=[2, 2], enter='slam', accent={'had'})
B26 = L(26, (110, 720, 900, 220), 4, None, rows=1, enter='pop', accent={'one'})

def had(ctx, t):
    bg(ctx, t)
    one_card(ctx, t, cut[26] - 1, rot=-0.05 + 0.02 * C.noise1(t * 6, 3))        # it is about to change
    A26.draw(ctx, t); B26.draw(ctx, t)

CAM.cut(cut[26], 1.0)


A27 = L(27, (110, 50, 1240, 190), 0, 6, rows=1, enter='right', accent={'dad'})
B27 = L(27, (110, 870, 1100, 160), 6, None, rows=1, enter='pop', accent={'hundred', 'percent'})
SIGN, HUND = at('signed up'), at('hundred')

def dad(ctx, t):
    bg(ctx, t)
    k = C.out_cubic(C.lin(t, cut[27] - 0.2, at('Dad') + 0.25))
    with C.bleed():
        person(ctx, 1560 + (1 - k) * 700, 1080, 1.65, 'dad', [(0, 'proud'), (HUND, 'joy')], t, look_at=(-1, 0), hands=((-170, -200),))
    with C.at(ctx, 1560 + (1 - k) * 700 - 170 * 1.65, 1080 - 200 * 1.65 - 90):    # his phone: done
        look.block(ctx, lambda: C.rrect(ctx, -62, -104, 124, 208, 18), 'ink', shadow_k=0.5)
        flat(ctx, lambda: C.rrect(ctx, -52, -94, 104, 188, 12), 'secondary')
        C.line(ctx, [(-24, 4), (-6, 24), (28, -22)], S.ink, 12)
    f = C.smooth(C.lin(t, SIGN - 0.3, SIGN + 0.3))              # the counter turns over
    with C.at(ctx, 420, 560, sx=1.0, sy=max(abs(1 - 2 * f), 0.02)):
        big_number(ctx, -290, -260, 580, 520, 'TOTAL USERS', '1' if f < 0.5 else '2', 'primary')
    stamp(ctx, '+100%', 985, 470, 80, HUND, t, rot=-0.1, fill='accent', col='ink')
    look.confetti(ctx, t, HUND, 80, seed=5)
    A27.draw(ctx, t); B27.draw(ctx, t)

CAM.punch(HUND, 0.06).shake(HUND, 0.8)


A28 = L(28, (110, 50, 1100, 180), 0, 6, rows=1, enter='left', accent={'rocket'})
B28 = L(28, (1290, 300, 520, 600), 6, None, rows=4, enter='rise', accent={'up'})

def graph(ctx, t):
    bg(ctx, t)
    look.card(ctx, 110, 280, 1100, 700, 'paper', tag='graph')
    avatar(ctx, 190, 360, 46, 'founder', 'joy', t)
    C.text(ctx, '@founder', 256, 356, 30, S.ink, 'text', 'l')
    C.text(ctx, 'up and to the right. we are cooking.', 256, 400, 26, S.muted, 'text-medium', 'l')
    ox, oy = 250, 880
    C.line(ctx, [(ox, oy), (ox + 880, oy)], S.ink, 10); C.line(ctx, [(ox, oy), (ox, oy - 400)], S.ink, 10)
    for lab, yy in (('1', oy - 110), ('2', oy - 330)):
        C.text(ctx, lab, ox - 30, yy + 16, 34, S.ink, 'display', 'r')
    C.text(ctx, 'YESTERDAY', ox + 160, oy + 54, 24, S.muted, 'mono'); C.text(ctx, 'TODAY', ox + 720, oy + 54, 24, S.muted, 'mono')
    p0, p1 = (ox + 160, oy - 110), (ox + 720, oy - 330)
    g = C.inout(C.lin(t, at('graph'), at('up', 1, cut[28] + 1) + 0.2))
    if g > 0.005:
        C.line(ctx, [p0, (C.mix(p0[0], p1[0], g), C.mix(p0[1], p1[1], g))], S.col('primary'), 16)
    C.circle(ctx, *p0, 18, S.ink)
    if g > 0.98:
        C.circle(ctx, *p1, 18, S.ink)
    rk = at('rocket')
    fly = C.in_cubic(C.lin(t, at('going'), shot_end(28) + 0.2))    # the rocket keeps going: up, and on, and out of the picture
    ang = math.atan2(p1[0] - p0[0], -(p1[1] - p0[1]))
    with C.bleed():
        pop(ctx, C.mix(p0[0], p0[0] + 2200, fly), C.mix(p0[1] - 20, p0[1] - 20 - 2200 * 0.39, fly), C.lin(t, rk - 0.05, rk + 0.25),
            lambda: rocket(ctx, 0, 0, 0.9, ang, t, fire=C.lin(t, at('going') - 0.2, at('going')), body='soft'))
    A28.draw(ctx, t); B28.draw(ctx, t)


A29 = L(29, (110, 50, 1700, 180), 0, 5, rows=1, enter='slam', accent={'two'})
B29 = L(29, (685, 800, 550, 200), 5, None, rows=1, enter='pop', accent={'dad', 'mom'})
TWO, DAD1, MOMX = at('two'), at('Dad', 2), at('Mom', 6)

def frames(ctx, t, who_l, who_r, kl, kr, expr='joy'):
    for x, who, k in ((400, who_l, kl), (1520, who_r, kr)):
        with C.bleed():
            look.block(ctx, lambda x=x: C.rrect(ctx, x - 260, 300, 520, 900, 40), 'night')
            if k > 0.01:
                with C.clip(ctx, lambda x=x: C.rrect(ctx, x - 260, 300, 520, 900, 40)):
                    person(ctx, x, 1080 + (1 - C.swell(k)) * 700, 1.45, who, expr, t)
        C.text_box(ctx, 'USER 1' if who == 'mom' else 'USER 2', x - 260, 310, 520, 70, 26, S.muted, 'mono')

def two_a(ctx, t):
    bg(ctx, t)
    frames(ctx, t, 'dad', 'mom', C.lin(t, DAD1 - 0.5, DAD1), C.lin(t, MOMX - 0.5, MOMX))
    k = C.lin(t, TWO - 0.5, TWO)
    if k > 0.01:
        with C.at(ctx, 960, 510, scale=(1.3 - 0.3 * C.inout(k)) * (1 + 0.04 * C.spring(t, TWO))):
            C.group(ctx, lambda: big_number(ctx, -220, -230, 440, 460, 'TOTAL USERS', '2', 'primary'), C.smooth(k))
    A29.draw(ctx, t); B29.draw(ctx, t)

CAM.punch(TWO, 0.05)


A30 = L(30, (100, 200, 330, 620), 0, 5, rows=5, enter='drop', accent={'two'})
B30 = L(30, (1500, 300, 320, 500), 5, None, rows=3, enter='slam', accent={'dad', 'mom'})
DAD2, MOM7 = at('Dad', 3), at('Mom', 7)
FLASH = MOM7 + 0.25

def photo(ctx, t):
    bg(ctx, t)
    with C.at(ctx, 960, 540, rot=-0.025):
        look.card(ctx, -500, -440, 1000, 880, 'paper', tag='photo')
        tape(ctx, 0, -440, 200)
        with C.clip(ctx, lambda: ctx.rectangle(-450, -390, 900, 640)):
            C.rect(ctx, -450, -390, 900, 640, S.col('night'))
            kd, km = C.swell(C.lin(t, DAD2 - 0.5, DAD2)), C.swell(C.lin(t, MOM7 - 0.5, MOM7))
            mood = [(0, 'happy'), (MOM7, 'joy')]
            person(ctx, -285, 250 + (1 - km) * 800, 1.22, 'mom', mood, t, look_at=(0.5, 0))
            person(ctx, 285, 250 + (1 - kd) * 800, 1.22, 'dad', 'proud', t, look_at=(-0.5, 0))
            person(ctx, 0, 300, 1.42, 'founder', mood, t, logo=True)
        C.text_box(ctx, 'the whole user base', -450, 270, 900, 150, 60, S.ink, 'hand')
    A30.draw(ctx, t); B30.draw(ctx, t)


# =====================================================================================================
# OUTRO
# =====================================================================================================
A31 = L(31, (110, 55, 1300, 170), 0, 4, rows=1, enter='pop', accent={'mom'})
B31 = L(31, (1110, 890, 700, 140), 4, None, rows=1, enter='slam', accent={'five', 'stars'})
A32 = L(32, (110, 55, 480, 150), 0, 2, rows=1, enter='pop', fname='hand')
V32 = L(32, (450, 640, 400, 190), 2, 4, rows=1, enter='grow', style='plain', fill='ink', fname='hand', upper=False)
N32 = L(32, (900, 640, 600, 190), 4, None, rows=2, enter='pop', style='plain', fill='ink', fname='hand', upper=False)
FIVE, CALL = at('five'), at('call')

def review_card(ctx, t, stars, mood='joy'):
    look.card(ctx, 380, 260, 1160, 600, 'paper', tag='review')
    tape(ctx, 960, 260, 200)
    avatar(ctx, 520, 390, 92, 'mom', mood, t)
    C.text(ctx, 'Mom', 650, 386, 58, S.ink, 'display', 'l')
    look.pill(ctx, 'VERIFIED USER', 790, 448, 24, 'secondary', 'ink', 'mono', shadow=False)
    W.stars(ctx, 960, 560, 52, 5, 5, C.mixc(S.paper, S.muted, 0.35))        # five empty places
    W.stars(ctx, 960, 560, 52, 5, stars, 'accent')

def review(ctx, t):
    bg(ctx, t)
    k = C.land(t, cut[31] + 0.35, 0.7, C.swell)               # half there at the cut: no dark gap after the photo
    if k > 0.01:
        with C.at(ctx, 960, 560, scale=0.7 + 0.3 * k):
            ctx.translate(-960, -560)
            C.group(ctx, lambda: review_card(ctx, t, 5 * C.lin(t, FIVE, at('stars') + 0.55), [(0, 'happy'), (at('stars') + 0.55, 'joy')]), C.smooth(k))
    A31.draw(ctx, t); B31.draw(ctx, t)

def call(ctx, t):
    bg(ctx, t)
    review_card(ctx, t, 5)
    ringing(ctx, t, 1688, 620, 0.78)
    person(ctx, 235, 1080, 0.9, 'founder', [(0, 'happy'), (CALL, 'shock')], t, look_at=(1, -0.5))
    A32.draw(ctx, t); V32.draw(ctx, t); N32.draw(ctx, t)

def ringing(ctx, t, x, y, s):
    """Mom is calling. The phone slides in, then shakes sideways while it rings."""
    k = C.out_cubic(C.lin(t, CALL - 0.1, CALL + 0.3))
    if k <= 0.01:
        return
    def screen(w, h):
        C.rect(ctx, 0, 0, w, h, S.col('night'))
        avatar(ctx, w / 2, 170, 78, 'mom', 'happy', t, 'secondary')
        C.text_box(ctx, 'MOM', 0, 270, w, 70, 44, S.paper, 'display')
        C.text_box(ctx, 'calling...', 0, 336, w, 50, 24, S.muted, 'mono')
        C.circle(ctx, w / 2 - 62, 440, 36, S.col('primary')); C.circle(ctx, w / 2 + 62, 440, 36, S.col('accent'))
    with C.bleed():
        phone(ctx, x + (1 - k) * 520 + 9 * C.wob(t, 11.0) * k, y, s, 0.07, screen)


TITLE_T = END + 0.45

def end(ctx, t):
    bg(ctx, t)
    def pc(i, ch):
        a = C.out_back(C.lin(t, END + 0.1 + i * 0.05, END + 0.45 + i * 0.05))
        return (0, (1 - a) * 160, 0, max(a, 0.001))
    look.title(ctx, 'ONE USER', 960, 490, 186, 'paper', per_char=pc if t < END + 1.2 else None)
    k = C.lin(t, END + 0.9, END + 1.3)
    C.group(ctx, lambda: C.text(ctx, 'a song video drawn entirely in code', 960, 640, 44, S.col('accent'), 'hand'), k)
    pop(ctx, 960, 790, C.lin(t, END + 1.5, END + 1.8), lambda: look.pill(ctx, 'made with motionkit', 0, 0, 34, 'paper', 'ink', 'mono'))
    pop(ctx, 420, 912, C.lin(t, END + 2.0, END + 2.3), lambda: look.pill(ctx, 'TOTAL USERS: 2', 0, 0, 32, 'primary', 'paper', 'display'), rot=-0.05)
    pop(ctx, 1480, 912, C.lin(t, END + 2.3, END + 2.6), lambda: look.pill(ctx, '3 MISSED CALLS: MOM', 0, 0, 30, 'accent', 'ink', 'display'), rot=0.04)


lyrics.check(LYR)

FN = [quit_, built, dash, posted, liked, courses, one_a, pays_a, stuff_a, mom_a1, mom_a2, cofounder, wrote, asked, chart, pre, comment,
      one_b, pays_b, stuff_b, mom_b1, mom_b2, launched, pivot, bots, back, had, dad, graph, two_a, photo, review, call]
SHOTS = []
for i, fn in enumerate(FN):
    SHOTS.append((cut[i], shot_end(i), fn))
    if i == 25:
        SHOTS.append((INST, cut[26], night))
SHOTS.append((END, DUR, end))
# a clock wipe sweeps the evening round into the night shift (a film over 20 s has a designed seam)
SEAMS = {INST: tr.clock()}


def post(fr, t):
    fr = fx.grain(fr, t, S.grain)
    if FLASH - 0.08 <= t < FLASH + 0.6:                        # the camera flash of the family photo
        fr = fx.flash(fr, 0.75 * (C.lin(t, FLASH - 0.08, FLASH) if t < FLASH else 1 - C.out_cubic(C.lin(t, FLASH, FLASH + 0.6))))
    return fr


FORENSICS = [(SIGN - 0.2, SIGN + 0.2, 'the counter card turns over: edge on, the dark wall shows for a moment'),
             (FLASH - 0.1, FLASH + 0.35, 'the camera flash of the family photo')]
