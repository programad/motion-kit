"""FRAMING REEL: one scene of two people talking in the park, cut by the rules of motionkit/framing.py. Every shot's
camera is worked out from the people's own anchors (head top, eyes, chin, waist, knees, feet), and the cut is checked
as numbers (the EXPECT below runs framing.report inside --check). A demo and review film.

    python -m motionkit.storyboard examples/framing-reel/storyboard.csv --film examples/framing-reel/film.py
    python -m motionkit.render examples/framing-reel/film.py --check
    python -m motionkit.pace examples/framing-reel/film.py
    python -m motionkit.render examples/framing-reel/film.py --sheet out/framing/sheet.png
    python -m motionkit.preview examples/framing-reel/film.py --out out/framing

Sam asks Iris to a picnic on Saturday; she will go if it is sunny; he is sure it is always sunny. She checks her
phone: ninety per cent rain. His face falls as the camera pushes in, she teases him, and the rain comes down on them
as the camera pulls back out wide. The cut: an establishing wide, a two-shot, over the shoulder onto him and the
reverse onto her at the same size, an insert of the phone, a push-in on the turn, his close-up answered by hers at
the same size with eye-lines that meet, and out wide. Each shot is named on a pill with its numbers.
"""
import math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, music, fx, vfx, comic, scenes, together as TG, figure as F
from motionkit import framing as FR, transitions as tr
from motionkit.camera import Camera
from motionkit.timing import Track

S = style.load('brand.json')
BPM = 96
BEAT = 60 / BPM                             # 0.625 s
BAR = 4 * BEAT                              # 2.5 s
BED = dict(mood='bright', bpm=BPM, seed=23)  # a bright bed made in code (docs/RULES.md, Music beds)
CAM = Camera()
SHOTS = []
CUES = []

SAM, IRIS = 'pop-sam', 'pop-iris'
PARK = scenes.load('park')
PHONE = scenes.load('phone-screen')
LAY = PARK.layout()
X0, Y0 = LAY['path'][0] - 120, LAY['path'][1]       # the ground point between the two, on the park path
H0 = LAY['person_h']
OV = FR.over_view()                                  # the angle that brings them close for over the shoulder

# the lines: (start, end, who, words); the talk move takes the same turns, so mouths and gestures follow the words
LINES = [
    (0.625, 2.9, 'a', 'Picnic on Saturday?'),
    (4.375, 6.6, 'b', "Only if it's sunny."),
    (8.125, 9.75, 'a', "It's always sunny!"),
    (10.625, 11.6, 'b', 'Let me check.'),
    (15.625, 16.7, 'b', 'Ninety per cent.'),
    (19.375, 20.75, 'b', 'Always sunny?'),
    (24.375, 25.9, 'a', 'Sunday, then?'),
]
TURNS = tuple((a, b, w) for a, b, w, _ in LINES)

# how each one feels, over their talking: (time, expression, how much); each change eases over a third of a second
MOODS = {
    'a': [(0.0, 'neutral', 0.0), (7.7, 'smug', 0.8), (10.3, 'smug', 0.45), (15.0, 'smug', 0.8), (15.95, 'surprised', 0.9),
          (16.8, 'sad', 1.0), (21.6, 'worried', 0.7), (24.1, 'excited', 0.6)],
    'b': [(0.0, 'neutral', 0.0), (4.2, 'skeptical', 0.5), (6.9, 'skeptical', 0.3), (8.3, 'skeptical', 0.7),
          (10.4, 'neutral', 0.0), (11.5, 'thinking', 0.5), (15.0, 'deadpan', 0.7), (18.9, 'smug', 0.9),
          (22.3, 'surprised', 0.6), (25.9, 'laugh', 1.0)],
}
MOUTH = ('open', 'width', 'round', 'bite', 'tongueUp', 'teeth', 'mouthSkew', 'wavy')
DIAL = [(0.0, 0.0), (3.75, 0.06), (7.5, 0.12), (10.0, 0.18), (12.5, 0.26), (15.0, 0.36), (18.75, 0.5), (21.25, 0.53),
        (22.5, 0.62), (25.0, 0.76), (28.75, 0.88)]   # the park's weather: sun, clouds, rain, then dusk with the lamp


def ramp(t, a, b):
    """0 before a, 1 after b, eased between"""
    return C.smooth(C.lin(t, a, b))


def dial_at(t):
    """the park's dial at t: the sky clouds over through the talk and the rain sets in at the end"""
    for (ta, va), (tb, vb) in zip(DIAL, DIAL[1:]):
        if ta <= t < tb:
            return C.mix(va, vb, C.smooth(C.lin(t, ta, tb)))
    return DIAL[-1][1]


def rain_at(t):
    """how hard it rains at t (the park's own curve of its dial)"""
    return C.smooth(C.clamp((dial_at(t) - 0.55) / 0.25))


def feel(base, keys, t, speaking):
    """the face of the talk move, moved toward the mood of the moment; the mouth stays the words' while speaking"""
    keep = {'lookX'} | (set(MOUTH) if speaking else set())

    def toward(name, w):
        e = F.EXPR[name]
        out = {k: (v if k in keep else C.mix(v, e.get(k, v), w)) for k, v in base.items()}
        if speaking:
            out['smile'] = C.mix(base['smile'], e['smile'] * 0.5, w)
        return out
    i = max(j for j, k in enumerate(keys) if k[0] <= t)
    cur = toward(keys[i][1], keys[i][2])
    if i == 0:
        return cur
    u = C.smooth(C.lin(t, keys[i][0], keys[i][0] + 0.35))
    if u >= 1:
        return cur
    prev = toward(keys[i - 1][1], keys[i - 1][2])
    return {k: C.mix(prev[k], cur[k], u) for k in cur}


_SOLVED = {}


def scene_at(t, view):
    """the two talking at t, seen from `view` (degrees), solved (not drawn): a together.Scene, kept for the overlay"""
    key = (round(t, 4), round(view, 3))
    if key not in _SOLVED:
        if len(_SOLVED) > 64:
            _SOLVED.clear()
        sc = TG.Scene(SAM, IRIS, view)
        sc.kind = 'talk'
        TG.MOVES['talk'](sc, t, turns=TURNS)
        for P, who in ((sc.A, 'a'), (sc.B, 'b')):
            P.face = feel(P.face, MOODS[who], t, sc.speaker == who)
        # she looks down at her phone from the end of her line until she reads it out; his head drops with the news
        sc.B.pose['nod'] = sc.B.pose.get('nod', 0.0) + 24 * ramp(t, 11.5, 11.95) * (1 - ramp(t, 16.5, 17.1))
        sc.A.pose['nod'] = sc.A.pose.get('nod', 0.0) + 9 * ramp(t, 16.7, 17.3) * (1 - ramp(t, 23.8, 24.4))
        sc.solve(H0 / F.stature(sc.A.st), X0, Y0)
        _SOLVED[key] = sc
    return _SOLVED[key]


def people(t, view):
    """the two as framing Subjects (their anchors) at t from `view`"""
    return FR.pair(scene_at(t, view))


def park(ctx, t, view, close=False, crowd=True):
    """the park and the two in it at t; the rain's streaks are drawn by the overlay, at the screen's own scale.
    close=True for a close-up: the leaves the wind carries past are left out (ten times their size they would
    flash across a face as blobs); crowd=False leaves out the people strolling far off"""
    d = dial_at(t)
    PARK.back(ctx, t, d, crowd=crowd)
    TG.paint(ctx, scene_at(t, view))
    PARK.front(ctx, t, min(d, 0.35) if close else d, rain=False)


# ---------------------------------------------------------------------------------------------- the shots
PLAN = []          # (t0, t1, name, view, framing or move(a, b)) of every shot, for the overlay and the framing check


def shot(t0, t1, name, view, fr):
    """add the function as a shot from t0 to t1, on the framing fr (a Framed, or FR.move(a, b) for a push or pull)"""
    def put(fn):
        def run(ctx, t, fn=fn):
            fn(ctx, t)
        run.__doc__, run.__name__ = fn.__doc__, fn.__name__
        SHOTS.append((t0, t1, run))
        PLAN.append((t0, t1, name, view, fr))
        return fn
    return put


T = [0.0, 3.75, 7.5, 10.0, 12.5, 15.0, 18.75, 21.25, 28.75]       # the cuts, each on a beat; places change on a bar

# 1 an establishing wide, pushing in a little
_p = people(1.75, 0.0)
WIDE_IN = FR.move(FR.shot('wide', _p, zoom=1.0, label='establishing wide'),
                  FR.shot('wide', _p, zoom=1.12, label='establishing wide'))


@shot(T[0], T[1], 'ESTABLISHING WIDE', 0.0, WIDE_IN)
def establish(ctx, t):
    """the park on a sunny afternoon, the two on the path: he asks her to a picnic"""
    park(ctx, t, 0.0)


CUES += [(LINES[0][0], 'pop')]

# 2 a two-shot
TWO = FR.shot('two-shot', people(5.5, 0.0), label='two-shot')


@shot(T[1], T[2], 'TWO-SHOT', 0.0, TWO)
def two_shot(ctx, t):
    """both of them, balanced: she will go if it is sunny (no strollers: one would stand cut in half at the edge)"""
    park(ctx, t, 0.0, crowd=False)


CUES += [(LINES[1][0], 'pop')]

# 3 over her shoulder onto him, and 4 the reverse over his shoulder onto her, at the same zoom
OTS_SAM = FR.shot('over-shoulder', people(8.75, OV), on=SAM, label='over the shoulder')
OTS_IRIS = FR.shot('over-shoulder', people(11.0, -OV), on=IRIS, zoom=OTS_SAM.zoom, label='reverse')


@shot(T[2], T[3], 'OVER THE SHOULDER', OV, OTS_SAM)
def over_her(ctx, t):
    """over her shoulder onto him, smug: it is always sunny"""
    park(ctx, t, OV)


CUES += [(LINES[2][0], 'pop')]


@shot(T[3], T[4], 'REVERSE, SAME SIZE', -OV, OTS_IRIS)
def over_him(ctx, t):
    """the reverse, over his shoulder onto her: let me check; she looks down at her phone"""
    park(ctx, t, -OV)


CUES += [(LINES[3][0], 'pop'), (11.875, 'tick')]

# 5 the insert: her phone
PH = PHONE.layout()
SX, SY, SW, SH = PH['screen']
ASK = PH['bubbles'][1]                       # her question, on the right
REPLY = PH['bubbles'][2]                     # the forecast's answer, on the left
INSERT = FR.shot('insert', FR.thing((REPLY[0], ASK[1] - SH * 0.03, ASK[0] + ASK[2], REPLY[1] + REPLY[3] + SH * 0.06),
                                    'phone'), label='insert')
LANDS = T[4] + 2 * BEAT                      # the answer lands on the third beat


def chat(ctx, t):
    """the chat on her phone: her question, the dots while it types, the answer that lands"""
    def msg(box, words, fill, col, k):
        bx, by, bw, bh = box
        e = C.out_back(C.clamp(k))
        with C.at(ctx, bx + (bw if fill == 'primary' else 0), by + bh, scale=max(e, 0.01)):
            ctx.translate(-(bx + (bw if fill == 'primary' else 0)), -(by + bh))
            look.block(ctx, lambda: C.rrect(ctx, bx, by, bw, bh, bh * 0.35), fill, shadow=False, lw=3)
            with C.inside(ctx, bx, by, bw, bh, 'chat bubble', pad=6):
                C.group(ctx, lambda: C.text_lines(ctx, words, bx + bw * 0.08, by + bh * 0.14, bw * 0.84, bh * 0.72, 28,
                                                  S.col(col), 'text', pad=0.1),
                        C.clamp(k * 2))
    msg(ASK, ['Rain on', 'Saturday?'], 'primary', 'paper', 1.0)
    typing = C.clamp(C.lin(t, T[4] + 0.35, T[4] + 0.5)) * (1 - C.clamp(C.lin(t, LANDS - 0.1, LANDS)))
    if typing > 0:
        bx, by, bw, bh = REPLY
        look.block(ctx, lambda: C.rrect(ctx, bx, by + bh * 0.2, bw * 0.3, bh * 0.6, bh * 0.3), 'paper', shadow=False, lw=3)
        for k in range(3):
            a = 0.3 + 0.7 * max(0.0, math.sin(t * 7 - k * 0.8))
            C.circle(ctx, bx + bw * (0.08 + k * 0.07), by + bh * 0.5, bh * 0.07, C.alpha(S.ink, a * typing))
    if t >= LANDS:
        msg(REPLY, ['Rain, 90 %.', 'All day.'], 'soft', 'ink', C.lin(t, LANDS, LANDS + 0.3))


@shot(T[4], T[5], 'INSERT', 0.0, INSERT)
def phone(ctx, t):
    """her phone, close: she asked about Saturday, and the answer lands with a ding: rain, ninety per cent"""
    PHONE.back(ctx, t, 0.0, blank_chat=True)
    chat(ctx, t)
    PHONE.front(ctx, t, 0.0)


CUES += [(T[4], 'whoosh'), (LANDS, 'ding')]
CAM.punch(LANDS, 0.04)

# 6 the push-in on the turn: on him, from a medium close-up to a close-up as his face falls
_p6 = people(17.0, 40.0)
PUSH = FR.move(FR.shot('medium-close', _p6, on=SAM, label='push in'), FR.shot('close', _p6, on=SAM, label='push in'))


@shot(T[5], T[6], 'PUSH IN ON THE TURN', 40.0, PUSH)
def push_in(ctx, t):
    """back on him, still smug; ninety per cent, she says, and his face falls as the camera pushes in"""
    park(ctx, t, 40.0, close=True)


CUES += [(T[5], 'thud'), (LINES[4][0], 'pop'), (16.875, 'sad')]

# 7 her close-up, the reverse of his at the same size: eye-lines that meet
CU_IRIS = FR.shot('close', people(20.0, -40.0), on=IRIS, zoom=PUSH[1].zoom, label='close-up, reverse')


@shot(T[6], T[7], 'CLOSE-UP, REVERSE', -40.0, CU_IRIS)
def tease(ctx, t):
    """her close-up, the same size as his: always sunny?"""
    park(ctx, t, -40.0, close=True)


CUES += [(LINES[5][0], 'pop')]

# 8 out wide: from the two-shot back to the whole park as the rain comes down
_p8 = people(22.5, 0.0)
OUT = FR.move(FR.shot('two-shot', _p8, zoom_k=0.9, label='out wide'),       # a little wider than shot 2: a
              FR.shot('wide', _p8, zoom=1.0, label='out wide'))           # stroller stays whole, not cut at the edge
THUNDER = 22.5


@shot(T[7], T[8], 'OUT WIDE', 0.0, OUT)
def out_wide(ctx, t):
    """the camera pulls back as the rain comes down; thunder; Sunday, then? and she laughs; the lamp comes on"""
    park(ctx, t, 0.0)


CUES += [(THUNDER, 'thud'), (LINES[6][0], 'pop'), (26.25, 'tick'), (27.5, 'ding')]
CAM.shake(THUNDER, 0.6)

# the camera: a cut onto every framing, the moves eased inside their shots
for (t0, t1, name, view, fr) in PLAN:
    a, b = (fr if isinstance(fr, tuple) and len(fr) == 2 and isinstance(fr[0], FR.Framed) else (fr, fr))
    CAM.cut(t0, *a) if t0 > 0 else CAM.key(0.0, *a)
    if b is not a:
        end = {T[0]: T[1] - 0.05, T[5]: 18.3, T[7]: 24.375}[t0]
        CAM.key(end, *b, ease=C.smooth if t0 != T[0] else (lambda u: u))

DUR = T[-1]
TRACK = Track(**music.grid(DUR, 'bright', BPM))
SEAMS = {T[4]: tr.push(x=C.W * 0.5, y=C.H * 0.9)}      # down into her phone, on the bar line
HOLDS = []
FADES = (0.0, 1.0)                                      # the delivered file closes to black in the rain
EXPECT = [FR.expect([fr for *_, fr in PLAN])]           # the cut, checked by the framing rules


# ---------------------------------------------------------------------------------------------- the overlay
def screen_pt(t, x, y):
    """a point of the drawing on the screen under the camera at t"""
    z, cx, cy = CAM.view(t)
    dx, dy, _ = CAM.jitter(t)
    return C.W / 2 + dx + (x - cx) * z, C.H / 2 + dy + (y - cy) * z


def plan_at(t):
    """the shot plan entry at t"""
    for p in PLAN:
        if p[0] <= t < p[1]:
            return p
    return PLAN[-1]


def faces(t, view):
    """the faces on the screen at t: [(name, (x0, y0, x1, y1), mouth (x, y), gaze)]"""
    out = []
    for s in people(t, view):
        x0, y0, x1, y1 = s.face()
        p0, p1 = screen_pt(t, x0, y0), screen_pt(t, x1, y1)
        out.append((s.name, (p0[0], p0[1], p1[0], p1[1]), screen_pt(t, s.x, s.a['mouth']), s.gaze))
    return out


LABEL_Y = C.H - 92
SIZE = 50


def bubble_size(words):
    """(w, h) of a speech bubble for these words"""
    w = C.text_w(words.upper(), SIZE, 'text')
    if w < 330:
        return w / 0.62 + 60, 170
    return C.clamp(w * 0.55 + 150, 330, 560), 220             # a long line in two, so the bubble stays round


def _overlap(a, b):
    return max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))


_PLACED = {}


def place(line):
    """where a line's bubble sits for the whole line (x, y, w, h): beside the speaker's face on the side they look
    to, never over a face or the shot's name, inside the safe area; off screen, at the edge they are past"""
    if line in _PLACED:
        return _PLACED[line]
    t0, t1, who, words = line
    view = plan_at(t0)[3]
    w, h = bubble_size(words)
    mx, my = C.W * 0.05, C.H * 0.05
    name = SAM if who == 'a' else IRIS
    cands = []
    samples = [t0 + 0.02, (t0 + t1) / 2, t1]
    fs = [faces(s, view) for s in samples]
    me = [next(f for f in ff if f[0] == name) for ff in fs]
    (fx0, fy0, fx1, fy1), (mx_, my_), g = me[0][1], me[0][2], me[0][3]
    off = mx_ > C.W or mx_ < 0
    side = 1 if g > 0 else -1
    if off:
        side = 1 if mx_ > C.W else -1
        cands.append((C.W - mx - w if side > 0 else mx, C.H * 0.16))
        cands.append((C.W - mx - w if side > 0 else mx, C.H * 0.3))
    fw_, fh_ = fx1 - fx0, fy1 - fy0
    cx, cy = (fx0 + fx1) / 2, (fy0 + fy1) / 2
    for dx, dy in ((0.7, -1.0), (0.45, -1.3), (0.95, -0.6), (0.1, -1.45), (1.1, -0.2), (-0.8, -1.0)):
        bx = cx + side * (dx * (fw_ / 2 + w / 2) + (14 if dx > 0 else -14)) - w / 2
        by = cy + dy * (fh_ / 2 + h / 2) - h / 2
        cands.append((bx, by))
    label = (60, LABEL_Y - 60, 820, C.H)
    best = None
    for i, (bx, by) in enumerate(cands):
        bx, by = C.clamp(bx, mx, C.W - mx - w), C.clamp(by, my, C.H - my - h)
        box = (bx, by, bx + w, by + h)
        bad = sum(_overlap(box, (f[1][0] - 20, f[1][1] - 20, f[1][2] + 20, f[1][3] + 20)) for ff in fs for f in ff)
        bad += _overlap(box, label)
        score = bad + i * 50.0
        if best is None or score < best[0]:
            best = (score, (bx, by, w, h))
    _PLACED[line] = best[1]
    return best[1]


def bubbles(ctx, t):
    """the speech bubble of whoever is talking, its tail toward the mouth, gone before the cut"""
    for line in LINES:
        t0, t1, who, words = line
        p = plan_at(t0)
        if not t0 - 0.05 <= t < min(t1 + 0.55, p[1]):
            continue
        k = C.clamp(C.lin(t, t0 - 0.05, t0 + 0.25))
        fade = 1 - C.clamp(C.lin(t, t1 + 0.25, t1 + 0.55))
        bx, by, w, h = place(line)
        name = SAM if who == 'a' else IRIS
        f = next(f for f in faces(t, p[3]) if f[0] == name)
        tx, ty = f[2]
        (fx0, fy0, fx1, fy1) = f[1]
        cx, cy = bx + w / 2, by + h / 2
        d = math.hypot(tx - cx, ty - cy)
        stop = 0.3 * (fx1 - fx0) + 0.08 * d        # the tail points at the mouth and stops short of the face
        if d > 1:
            tx, ty = tx - (tx - cx) / d * stop, ty - (ty - cy) / d * stop
        tx, ty = C.clamp(tx, -40, C.W + 40), C.clamp(ty, -40, C.H + 40)

        def draw():
            inner = comic.balloon(ctx, bx, by, w, h, tail=(tx, ty), k=k)
            comic.say(ctx, words, inner, SIZE, k=k, tag='line %s' % words)
        C.group(ctx, draw, fade)


def label(ctx, t):
    """the shot's name, and what framing.describe measures of it, on two pills at the bottom left"""
    t0, t1, name, view, fr = plan_at(t)
    k = C.clamp(C.lin(t, t0 + 0.1, t0 + 0.35))
    if k <= 0:
        return
    a, b = fr if isinstance(fr, tuple) and len(fr) == 2 and isinstance(fr[0], FR.Framed) else (fr, fr)
    nums = FR.describe(a) if b is a or b.kind == a.kind else '%s  >  %s' % (FR.SHORT[a.kind], FR.describe(b))
    w, _ = C.pill_size(name, 30, 'display')

    def draw():
        look.pill(ctx, name, 96 + w / 2, LABEL_Y - 44, 30, fill='ink', col='paper', fname='display', shadow=False, tag='shot name')
        w2, _ = C.pill_size(nums, 22, 'mono')
        look.pill(ctx, nums, 96 + w2 / 2, LABEL_Y + 8, 22, fill='paper', col='ink', fname='mono', shadow=False, tag='shot numbers')
    C.group(ctx, draw, k)


def overlay(ctx, t):
    """the rain at the screen's own scale, the thunder's flash, the bubbles, the shot's name"""
    r = rain_at(t)
    if r > 0.01 and t >= T[6]:
        vfx.rain(ctx, t, n=int(40 + 140 * r), col=C.mixc(S.paper, S.primary, 0.15), lean=0.12, speed=1700,
                 length=(28, 72), lw=2.4, a=0.25 + 0.3 * r, seed=4)
    fl = C.clamp(C.lin(t, THUNDER - 0.04, THUNDER)) * (1 - C.clamp(C.lin(t, THUNDER + 0.05, THUNDER + 0.5)))
    if fl > 0:
        with C.bleed():
            C.rect(ctx, -10, -10, C.W + 20, C.H + 20, C.alpha(S.paper, 0.55 * fl))
    bubbles(ctx, t)
    label(ctx, t)


def post(fr, t):
    return fx.vignette(fr, 0.12)
