"""A template: a 15 second thank-you that a made-up community platform sends to each customer community.

The values (who, how many members, in how long, their colour and logo) come from template.json and one row of
customers.csv. One version, with the defaults:
    python -m motionkit.render examples/thank-you/film.py --sheet out/thank-you.png
Every customer, checked first, then rendered:
    python -m motionkit.batch examples/thank-you/film.py examples/thank-you/customers.csv --out out/thank-you

Built to take any value the template allows: every text sits in a box that shrinks it, the chart scales to the
number of months, text on the customer's colour takes ink or paper (whichever reads), a customer without a logo
gets their initials, and a voice column adds a spoken "Thank you, <name>!" (extremes.csv tests the limits).
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..')))
sys.path.insert(0, os.path.join(HERE, '..', 'kerfuffle'))
from motionkit import core as C, look, widgets as W, fx, template
from motionkit.timing import Track
from motionkit.camera import Camera
import cast                                      # Kerfuffle's cast and brand: the sender of the thank-you
from cast import S, blip, member, say

V = template.load()                              # this version: the defaults, or one row of the batch
template.apply_brand(V)                          # the customer's colour becomes the brand colour 'customer'

DUR = 16.0
FADES = (0.5, 1.0)
BED_SKIP = 8.081                                 # a bar line of the music bed: the film starts on the one
TRACK = T = Track.load('.', beats_from='../kerfuffle/timing/bed', beats_offset=-BED_SKIP)
AUDIO = [dict(file='../kerfuffle/audio/bed.mp3', gain=-6, skip=BED_SKIP, fade_out=1.2)]
CAM = Camera()
beat, bar = T.beat_near, T.bar_near
B = 60 / T.bpm                                   # one beat, in seconds

c1 = bar(4.3)                                    # scene changes on bar lines
c2 = bar(8.6)
c3 = beat(11.85)

COLORS = ('customer', 'soft', 'secondary', 'accent')


def initials(name):
    """up to two letters from the first words of a name: 'Night Owl Chess Club' -> 'NO'"""
    words = [w for w in name.replace('&', ' ').split() if w[:1].isalnum()]
    return ''.join(w[0] for w in words[:2]).upper() or '?'


def mark(ctx, cx, cy, s, tile='customer'):
    """the customer's logo (a PNG) in a rounded tile of size s, or their initials on a tile when there is none"""
    x, y = cx - s / 2, cy - s / 2
    if V.logo:
        look.block(ctx, lambda: C.rrect(ctx, x, y, s, s, s * 0.22), 'paper')
        with C.clip(ctx, lambda: C.rrect(ctx, x, y, s, s, s * 0.22)):
            C.image(ctx, V.logo, x, y, s, s, 'cover', tag='logo')
        look.ink(ctx, lambda: C.rrect(ctx, x, y, s, s, s * 0.22))
    else:
        look.block(ctx, lambda: C.rrect(ctx, x, y, s, s, s * 0.22), tile)
        C.log_box(ctx, x, y, s, s, 'logo')
        C.text_box(ctx, initials(V.community), x, y, s, s, s * 0.42, S.col(S.on(tile)), 'display')


def crowd(ctx, t, dim=0.0):
    """rows of members drifting across the whole picture, one in four in the customer's colour"""
    with C.bleed():
        sp, r = 170, 58
        off = (t * 64) % sp
        for j in range(-1, 8):
            for i in range(-1, 13):
                x = i * sp + off + (j % 2) * sp / 2
                y = j * 150 + 40
                k = (i * 7 + j * 3) % 11
                awake = t > 0.3 * k
                member(ctx, x, y, r, COLORS[k % 4] if awake else 'muted', 'happy' if awake else 'sleepy', t, seed=k,
                       asleep=not awake, tag=None)
        if dim:
            C.rect(ctx, -10, -10, C.W + 20, C.H + 20, C.alpha(S.bg, dim))


# ---------- 1. the hook: the number, counting up, over a crowd that wakes up ----------
def hook(ctx, t):
    look.backdrop(ctx, t)
    crowd(ctx, t, 0.35)
    k = C.out_cubic(C.lin(t, 0.0, 0.6))
    with C.at(ctx, 960, 540, scale=0.94 + 0.06 * k):
        look.card(ctx, -540, -330, 1080, 660, 'paper', 44, 'count')
        mark(ctx, -400, -205, 150)
        C.text_box(ctx, V.community, -300, -280, 790, 150, 66, S.ink, 'display', 'l')
        C.text_box(ctx, 'JUST REACHED', -540, -110, 1080, 70, 30, S.muted, 'text')
        hit = beat(2.1)
        n = V.members * C.out_cubic(C.lin(t, 0.0, hit))
        s = C.fit_size(W.commas(V.members), 960, 170, 'display')
        with C.at(ctx, 0, 0, scale=1 + 0.06 * C.spring(t, hit, 3.0, 6.0)):
            look.title(ctx, W.commas(n), 0, 125, s, 'customer')
        kk = C.land(t, hit + B, 0.3)
        if kk > 0.01:
            with C.at(ctx, 0, 240, scale=kk):
                look.pill(ctx, 'MEMBERS', 0, 0, 44, 'accent', 'ink', 'display')

CAM.punch(beat(2.1), 0.05)


# ---------- 2. how long it took: a bar for every month, the last one is the milestone ----------
def growth(ctx, t):
    look.backdrop(ctx, t)
    m = V.months
    label = f'IN {m} MONTH' + ('' if m == 1 else 'S')
    k = C.land(t, c1 + B, 0.3)
    with C.at(ctx, 960, 150, scale=max(k, 0.001)):
        look.pill(ctx, label, 0, 0, 54, 'ink', 'paper', 'display')
    n = min(m, 12)                               # at most 12 bars: a long story is drawn in 12 steps
    area = min(1150, n * 190)                    # the chart is as wide as its bars need, centred left of Blip
    x0, base, full = 805 - area / 2, 900, 560
    bw = min(area / n * 0.68, 150)                # a short story keeps slim bars
    C.rect(ctx, x0 - 40, base - 3, area + 80, 8, S.ink, 4)
    last = c1 + 2 * B + (n - 1) * 0.1 + 0.3
    for i in range(n):
        t0 = c1 + 2 * B + i * 0.1
        kb = C.out_back(C.lin(t, t0, t0 + 0.3))
        if kb <= 0.001:
            continue
        h = max(14, full * ((i + 1) / n) ** 1.7) * kb
        x = x0 + i * area / n + (area / n - bw) / 2
        look.block(ctx, lambda x=x, h=h: C.rrect(ctx, x, base - h, bw, h, min(10, bw / 3)), 'customer' if i == n - 1 else 'soft')
    kl = C.land(t, beat(last + 0.2), 0.3)
    if kl > 0.01:
        xl = x0 + (n - 1) * area / n + area / n / 2
        with C.at(ctx, min(xl, 1420), base - full - 70, scale=kl):
            look.pill(ctx, W.commas(V.members), 0, 0, 46, 'customer', S.on('customer'), 'display')
    blip(ctx, 1650, 930, 1.05, 'joy' if t > last else 'happy', t, wave=C.lin(t, last, last + 0.3))


# ---------- 3. their busiest channel, talking ----------
CHAT = (('Jun', 'Welcome, new folks!'), ('Lee', "Who's in for Friday?"), ('Mo', '+1, see you there'),
        ('Rae', 'Best corner of the internet.'))


def channel(ctx, t):
    look.backdrop(ctx, t, 'bg')
    kw = C.out_back(C.lin(t, c2, c2 + 0.35))
    with C.at(ctx, 700, 540, scale=0.9 + 0.1 * kw):
        bx, by, bw, bh = W.window(ctx, -520, -390, 1040, 780, V.top_channel)
        for i, (who, msg) in enumerate(CHAT):
            t0 = c2 + B * (1 + i)
            k = C.lin(t, t0 - 0.15, t0 + 0.15)
            W.chat_row(ctx, bx + 30, by + 24 + i * 170, bw - 60, who, msg, COLORS[i % 4], k, h=150)
    k = C.land(t, c2 + B, 0.3)
    with C.at(ctx, 1530, 200, scale=max(k, 0.001)):
        look.pill(ctx, 'YOUR BUSIEST', 0, 0, 34, 'accent', 'ink', 'display')
    with C.at(ctx, 1530, 290, scale=max(C.land(t, c2 + 2 * B, 0.3), 0.001)):
        look.pill(ctx, 'CHANNEL', 0, 0, 34, 'accent', 'ink', 'display')
    with C.at(ctx, 1530, 410, scale=max(C.land(t, c2 + 3 * B, 0.3), 0.001)):
        look.pill(ctx, V.top_channel, 0, 0, C.fit_size(V.top_channel, 480, 44, 'display'), 'customer', S.on('customer'), 'display')
    blip(ctx, 1530, 930, 1.15, 'love' if t > c2 + 3 * B else 'happy', t, look_at=(-1, -0.2))


# ---------- 4. thank you ----------
def thanks(ctx, t):
    look.backdrop(ctx, t, 'customer', pattern='none')
    with C.bleed():
        C.group(ctx, lambda: look.burst(ctx, C.W / 2, C.H / 2, 0, 1600, 16, 'paper', rot=t * 0.25), 0.22)
    hit = c3 + B
    km = C.out_back(C.lin(t, c3, c3 + 0.35))
    with C.at(ctx, 960, 190, scale=max(km, 0.001)):
        mark(ctx, 0, 0, 150, 'paper')               # on the customer's own colour the tile is paper
    k = C.land(t, hit, 0.3)
    if k > 0.01:
        line2 = f'{V.first_name.upper()}!'
        s = min(C.fit_size('THANK YOU,', 1500, 150, 'display'), C.fit_size(line2, 1500, 150, 'display'))
        with C.at(ctx, 960, 540, scale=k):
            look.title(ctx, 'THANK YOU,', 0, -20, s, 'paper')
            look.title(ctx, line2, 0, s * 1.35 - 20, s, 'paper')
    kl = C.land(t, hit + 2 * B, 0.3)
    if kl > 0.01:
        with C.at(ctx, 960, 900, scale=kl):
            C.text_box(ctx, 'FROM ALL OF US AT', -400, -120, 800, 50, 26, S.col(S.on('customer')), 'text')
            cast.lockup(ctx, 0, 0, 64, 1.0, t)
    look.confetti(ctx, t, hit, 70, seed=3, dur=3.0)

CAM.punch(c3 + B, 0.05)

SHOTS = [(0.0, c1, hook), (c1, c2, growth), (c2, c3, channel), (c3, DUR, thanks)]

if V.voice:                                      # a spoken "Thank you, <name>!" lands with the title
    AUDIO.append(dict(file=V.voice, start=c3 + B, gain=2))

CUES = [(beat(2.1), 'thud', -4), (beat(2.1) + B, 'pop'), (c1 + B, 'pop'), (c2 + B, 'blip'), (c2 + 2 * B, 'blip'),
        (c2 + 3 * B, 'pop'), (c3 + B, 'thud', -3), (c3 + B, 'ding', -6)]
SFX_DB = -15


def post(fr, t):
    return fx.grain(fr, t, S.grain)

# Found by the first forensics pass on the rendered file (10 Dec 2026): two small one-frame changes at the edges in the opening. The film was approved as it is,
# so these are listed rather than changed; fixing them is a later round (docs/decisions.md, Forensics thresholds).
KNOWN = 'found by the first forensics pass, left as approved'
FORENSICS = [
    (1.08, 1.38, KNOWN),
    (2.52, 2.82, KNOWN),
]
