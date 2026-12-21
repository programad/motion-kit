"""motionkit core: canvas, colour, easing, type drawn from font outlines, shapes, containers, the safe log.

Every frame is drawn by code with pycairo. Nothing here knows about a brand: colours and fonts come in as arguments.
Sizes are in pixels of a 1920x1080 canvas (set MK_SIZE=1080x1920 for a vertical film before Python starts).
A text size is always the CAP HEIGHT in pixels, and y is the baseline.
"""
import math, os, random, zlib
from contextlib import contextmanager
import cairo
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen

W, H = (int(v) for v in os.environ.get('MK_SIZE', '1920x1080').split('x'))
FPS = 30
RS = 1.0            # the scale of the render in progress (0.25 for a quick look); the renderer sets it
T = 0.0             # the time of the frame in progress; the renderer sets it (the hand-drawn line boils with it)
ZOOM = 1.0          # how much the camera enlarges the shot being drawn (the renderer sets it; 1 on an overlay). Textures
                    # and wobbles divide by it, so a camera push enlarges a drawing instead of redrawing its strokes
CAMERA = None       # the film's camera, if it has one; the renderer sets it (depth layers read it for parallax)
KIT = os.path.dirname(os.path.abspath(__file__))
TAU = 2 * math.pi


# ---------- colour: an (r, g, b, a) tuple of floats ----------
def hexc(h, a=1.0):
    """'#RRGGBB' as a colour tuple (r, g, b, a)"""
    h = h.lstrip('#')
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)

def alpha(c, a):
    """the colour, more transparent (a multiplies its alpha)"""
    return (c[0], c[1], c[2], c[3] * a)

def shade(c, k):
    """k < 0 darker, k > 0 lighter, in the colour's own hue."""
    if k < 0:
        return (c[0] * (1 + k), c[1] * (1 + k), c[2] * (1 + k), c[3])
    return (c[0] + (1 - c[0]) * k, c[1] + (1 - c[1]) * k, c[2] + (1 - c[2]) * k, c[3])

def mixc(c1, c2, k):
    """the colour between c1 and c2 (k = 0..1)"""
    return tuple(c1[i] + (c2[i] - c1[i]) * k for i in range(4))

WHITE = (1.0, 1.0, 1.0, 1.0)
BLACK = (0.0, 0.0, 0.0, 1.0)

def src(ctx, c):
    """set the colour to draw with"""
    ctx.set_source_rgba(*c)


# ---------- time: easing. Every function takes x in 0..1 and returns 0..1 (some overshoot on purpose) ----------
def clamp(x, a=0.0, b=1.0):
    """x kept between a and b"""
    return a if x < a else b if x > b else x

def lin(t, t0, t1):
    """where t is between t0 and t1, as 0..1"""
    if t1 == t0:
        return 1.0 if t >= t1 else 0.0
    return clamp((t - t0) / (t1 - t0))

def mix(a, b, k):
    """the number between a and b (k = 0..1)"""
    return a + (b - a) * k

def smooth(x):
    """easing: gentle in and out"""
    x = clamp(x); return x * x * (3 - 2 * x)

def out_cubic(x):
    """easing: fast start, soft stop"""
    x = clamp(x); return 1 - (1 - x) ** 3

def in_cubic(x):
    """easing: soft start, fast end (for things that leave)"""
    x = clamp(x); return x ** 3

def inout(x):
    """easing: firm in and out (for a move between two rests)"""
    x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2

def out_back(x, s=1.9):
    """overshoots a little, then settles: the default for things that arrive"""
    x = clamp(x) - 1; return 1 + x * x * ((s + 1) * x + s)

def swell(x, s=1.2):
    """gathers speed, overshoots a little, settles: for anything big that appears. out_back covers half its way in one
    frame, and a card that fills a sixth of the screen then flickers in; give this one 0.5 s, 0.7 s for a third"""
    x = clamp(x) ** 1.4 - 1; return 1 + x * x * ((s + 1) * x + s)

def out_elastic(x):
    """easing: springs past the end and rings. Use it rarely"""
    x = clamp(x)
    if x in (0.0, 1.0):
        return x
    return 2 ** (-10 * x) * math.sin((x * 10 - 0.75) * TAU / 3) + 1

MIN_EASE = 0.25     # seconds. Nothing appears in one frame: every entrance eases over at least this long.

def land(t, hit, dur=0.3, fn=out_back):
    """0 -> 1, arriving ON `hit` (it starts `dur` earlier). Use it so that a thing lands on a word or a beat."""
    return fn(lin(t, hit - max(dur, MIN_EASE), hit))

def enter(t, t0, dur=0.3, fn=out_back):
    """0 -> 1, starting at t0."""
    return fn(lin(t, t0, t0 + max(dur, MIN_EASE)))

def leave(t, t1, dur=0.25):
    """1 -> 0, finished at t1."""
    return 1 - in_cubic(lin(t, t1 - dur, t1))

def spring(t, t0, f=3.2, damp=5.0):
    """a damped wobble after an impulse at t0: 0 before, swings, settles to 0. Add it to a scale or an angle."""
    d = t - t0
    return 0.0 if d < 0 else math.exp(-damp * d) * math.sin(TAU * f * d)

def wob(t, f=1.0, ph=0.0):
    """a sine wave of f cycles a second, -1..1: slow drift and sway"""
    return math.sin(TAU * f * t + ph)

# ---------- acting: the principles that make a move read as alive (anticipation, squash, follow-through, smear) ----------
def anticipate(t, t0, dur=0.6, back=0.12, wind=0.35):
    """0 -> 1 like `enter`, but it first winds up the other way (to -back) in the first `wind` share of `dur`, then
    goes, overshoots a little and settles: a crouch before a jump, a pull back before a throw."""
    x = lin(t, t0, t0 + max(dur, MIN_EASE))
    if x <= wind:
        return -back * smooth(x / wind)
    return -back + (1 + back) * out_back((x - wind) / (1 - wind), 1.4)


def squash(t, hits, amount=0.22, f=2.6, damp=7.0):
    """(sx, sy) with sx * sy = 1: a body that flattens on each impact in `hits` (seconds) and wobbles back to round.
    The volume stays the same, so it reads as soft and heavy, never as a scale pop. Use 0.1 to 0.2 on characters."""
    v = sum(spring(t, h, f, damp) for h in hits if h <= t)
    sy = max(0.4, 1 - amount * v)
    return 1 / sy, sy


def speed_stretch(vx, vy, k=0.00012, cap=0.25):
    """(angle, along, across): stretch a fast thing along its motion (vx, vy in px a second), keeping its area.
    Draw it rotated by angle, scaled (along, across), then rotated back."""
    sp = math.hypot(vx, vy)
    e = min(cap, sp * k)
    return math.atan2(vy, vx), 1 + e, 1 / (1 + e)


def velocity(fn, t, dt=1 / 120):
    """the speed of a moving point fn(t) -> (x, y), in px a second, as (vx, vy)"""
    (x0, y0), (x1, y1) = fn(t - dt), fn(t + dt)
    return (x1 - x0) / (2 * dt), (y1 - y0) / (2 * dt)


def follow(fn, t, f=1.8, damp=0.35, window=2.5, step=1 / 240):
    """follow-through: a value that chases fn(t) on a spring (an antenna, a tail, a scarf, hair, a hanging sign). It
    lags behind when fn moves, swings past when fn stops, and settles. f = swings a second, damp = 0..1 (0.2 springy,
    0.7 heavy). A pure function of t: the spring is simulated from `window` seconds before t, starting at rest."""
    w = TAU * f
    t0 = t - window
    x, v = fn(t0), 0.0
    n = max(1, int(window / step))
    h = window / n
    for i in range(n):
        target = fn(t0 + i * h)
        a = w * w * (target - x) - 2 * damp * w * v
        v += a * h
        x += v * h
    return x


def stagger(t, i, gap=0.06):
    """the time as part i of a group sees it: each part starts `gap` seconds after the one before (overlap)"""
    return t - i * gap


def stagger_by(t, i, delays):
    """like stagger, with a delay per part chosen by importance (the lead first, support after, decoration last):
    delays is a list of seconds, or a dict {i: seconds}. A uniform stagger reads as a machine"""
    return t - (delays[i] if not isinstance(delays, dict) else delays.get(i, 0.0))


def on_steps(t, n=2, fps=None):
    """t held for n frames at a time (animation on twos, threes): the pose steps while the camera stays smooth.
    A film sets ON = 2 to step every shot; use this for one element"""
    f = FPS if fps is None else fps
    return math.floor(t * f / n + 1e-6) * n / f


def on_twos(t):
    """t held for two frames at a time"""
    return on_steps(t, 2)


@contextmanager
def grow_from(ctx, ox, oy, k, fn=None):
    """a popover or a menu grows out of the thing that opened it: scale 0.9..1 about (ox, oy) as k goes 0..1 (with
    an opacity ramp in the block's own group). Use for things that open from a button; a modal stays centred"""
    e = (fn or out_cubic)(clamp(k))
    ctx.save()
    ctx.translate(ox, oy); ctx.scale(0.9 + 0.1 * e, 0.9 + 0.1 * e); ctx.translate(-ox, -oy)
    ctx.push_group()
    try:
        yield
    finally:
        ctx.pop_group_to_source(); ctx.paint_with_alpha(clamp(k * 1.6)); ctx.restore()


def _outline(ctx, path_fn, n):
    """n points evenly spaced along the first closed outline path_fn() draws, starting from its top-most point"""
    ctx.save(); ctx.new_path(); path_fn()
    flat = ctx.copy_path_flat(); ctx.new_path(); ctx.restore()
    pts = []
    for kind, p in flat:
        if kind in (cairo.PATH_MOVE_TO, cairo.PATH_LINE_TO):
            if kind == cairo.PATH_MOVE_TO and pts:
                break                                   # only the first outline
            pts.append(p)
    if len(pts) < 2:
        return [pts[0]] * n if pts else [(0.0, 0.0)] * n
    if pts[0] != pts[-1]:
        pts.append(pts[0])
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    total = sum(seg) or 1.0
    out, j, acc = [], 0, 0.0
    for i in range(n):
        d = total * i / n
        while j < len(seg) - 1 and acc + seg[j] < d:
            acc += seg[j]; j += 1
        u = (d - acc) / seg[j] if seg[j] else 0.0
        a, b = pts[j], pts[j + 1]
        out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
    # turn the same way (clockwise) and start at the top-most point, so two outlines line up
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(out, out[1:] + out[:1]))
    if area < 0:
        out.reverse()
    s = min(range(n), key=lambda i: (out[i][1], out[i][0]))
    return out[s:] + out[:s]


def morph(ctx, path_a, path_b, k, n=160):
    """add to the path a shape between two outlines (a dot becoming a search bar, a circle becoming a logo):
    both are resampled to n points along their length, turned the same way and started at their top, then blended.
    k 0..1 (ease it); draw it with look.block(ctx, lambda: core.morph(ctx, a, b, k), fill)"""
    A, B = _outline(ctx, path_a, n), _outline(ctx, path_b, n)
    if k <= 0:
        P = A
    elif k >= 1:
        P = B
    else:
        off = min(range(0, n, max(1, n // 40)), key=lambda o: sum((A[i][0] - B[(i + o) % n][0]) ** 2 +
                                                                  (A[i][1] - B[(i + o) % n][1]) ** 2 for i in range(0, n, 4)))
        P = [(a[0] + (B[(i + off) % n][0] - a[0]) * k, a[1] + (B[(i + off) % n][1] - a[1]) * k) for i, a in enumerate(A)]
    ctx.move_to(*P[0])
    for p in P[1:]:
        ctx.line_to(*p)
    ctx.close_path()


def motion_blur(ctx, draw, t, shutter=0.5, samples=10):
    """Draw `draw(t)` blurred along its own motion: the average of `samples` moments across `shutter` of a frame
    (0.5 = a film camera's half-frame shutter). Use it on things faster than about 1500 px a second; slow ones only
    get softer. Only the current moment is measured by the safe check."""
    dt = shutter / FPS / max(1, samples - 1)
    ctx.push_group()
    for k in range(samples):
        ti = t - (samples - 1 - k) * dt
        ctx.push_group()
        if k < samples - 1:
            with bleed():
                draw(ti)
        else:
            draw(ti)
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(1.0 / (k + 1))
    ctx.pop_group_to_source()
    ctx.paint()


_P = list(range(256)); random.Random(7).shuffle(_P); _P += _P
_G = [random.Random(i).uniform(-1, 1) for i in range(256)]

def noise1(x, seed=0):
    """smooth 1-D noise in about -1..1 (for drift and shake; the same every run)"""
    x += seed * 31.7
    i = math.floor(x); f = x - i
    a = _G[_P[i & 255]] * f
    b = _G[_P[(i + 1) & 255]] * (f - 1)
    u = f * f * (3 - 2 * f)
    return (a + (b - a) * u) * 2.0

def rnd(seed):
    """a repeatable random.Random: the same film renders the same pixels every time"""
    return random.Random(seed)


# ---------- the hand-drawn line: every outline wobbles a little and redraws itself a few times a second ----------
HAND = {'wobble': 0.0, 'boil': 8, 'misreg': (0.0, 0.0), 'text': 0.5}
"""wobble: px of wander of a line (0 = clean vector, 1.5 = a steady hand, 3 = loose); boil: redraws a second (the
"boil" of hand animation: 8 to 12, 0 = the line holds still); misreg: px the fill slips from its outline, like a
print out of register; text: how much of the wobble type gets (type must stay readable). style.load sets it from
brand.json "hand"."""


@contextmanager
def hand(wobble=1.6, boil=8, misreg=(3.0, 2.0), text=0.5):
    """draw a part of a film with the hand-drawn line (or `with hand(0):` to draw a part clean in a hand-drawn brand)"""
    old = dict(HAND)
    HAND.update(wobble=wobble, boil=boil, misreg=tuple(misreg), text=text)
    try:
        yield
    finally:
        HAND.clear(); HAND.update(old)


def hand_on():
    """whether the current brand draws with the hand-drawn line"""
    return HAND['wobble'] > 0


def grip(x, y):
    """where in the noise a shape's rough edge and grain start, from its place in its own frame: a noise seed that
    changes slowly and without a step (one bump of noise1 per 160 px), so two neighbours differ and yet a shape moved by
    its coordinates keeps its edge instead of drawing a new one every few px. For noise1's seed, never for rnd()."""
    return (x + 0.73 * y) * 0.0002


def wobble_path(ctx, amp=None, step=10.0, seed=0):
    """Replace the current path with a hand-drawn copy: flattened, then every point pushed along the line's normal by
    smooth noise of `amp` screen px. The noise follows the length along the line and where the shape starts in its own
    frame, so a shape that moves keeps its wobble, and it changes HAND['boil'] times a second, so the line lives."""
    amp = HAND['wobble'] if amp is None else amp
    if amp <= 0:
        return
    path = ctx.copy_path_flat()
    ctx.new_path()
    m = ctx.get_matrix()
    k = max(1e-4, math.sqrt(abs(m.xx * m.yy - m.xy * m.yx))) / RS / ZOOM     # user units -> screen px (at full size)
    a, st = amp / k, step / k
    tick = math.floor(T * HAND['boil']) if HAND['boil'] else 0
    subs, cur = [], []
    for kind, pts in path:
        if kind == cairo.PATH_MOVE_TO:
            if len(cur) > 1:
                subs.append((cur, False))
            cur = [pts]
        elif kind == cairo.PATH_LINE_TO:
            cur.append(pts)
        elif kind == cairo.PATH_CLOSE_PATH:
            if len(cur) > 1:
                subs.append((cur, True))
            cur = [cur[0]] if cur else []
    if len(cur) > 1:
        subs.append((cur, False))
    for pts, closed in subs:
        if closed and pts[0] != pts[-1]:
            pts = pts + [pts[0]]
        dense = [pts[0]]                                       # resample: a point every `step` px along the line
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            d = math.hypot(x1 - x0, y1 - y0)
            n = max(1, int(d / st))
            dense += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(1, n + 1)]
        sd = seed + grip(*pts[0]) + tick * 7.31
        out, s_len = [], 0.0
        N = len(dense)
        tot = sum(math.hypot(dense[j][0] - dense[j - 1][0], dense[j][1] - dense[j - 1][1]) for j in range(1, N)) * k / 70.0 or 1.0
        for i, (x, y) in enumerate(dense):
            px, py = dense[i - 1] if (i > 0 or closed) else dense[i]
            nx_, ny_ = dense[(i + 1) % N] if (i < N - 1 or closed) else dense[i]
            tx, ty = nx_ - px, ny_ - py
            tl = math.hypot(tx, ty) or 1.0
            if i:
                s_len += math.hypot(x - dense[i - 1][0], y - dense[i - 1][1])
            u = s_len * k / 70.0
            if closed:                                         # the noise meets itself where a closed line ends
                w = s_len * k / 70.0 / tot
                off = (1 - w) * noise1(u, sd) + w * noise1(u - tot, sd)
            else:
                off = noise1(u, sd)
            out.append((x - ty / tl * a * off, y + tx / tl * a * off))
        ctx.move_to(*out[0])
        for q in out[1:]:
            ctx.line_to(*q)
        if closed:
            ctx.close_path()


# ---------- the safe log: what the safe check measures ----------
LOG = None          # a list while the film is being measured, else None
_BLEED = 0

MISSING = set()     # (character, font file) drawn that the font has no glyph for (it shows as '?')
FOCUS = None        # a list while motionkit.sense looks closely: (x, y, r, what) in device pixels, one per hand, held
                    # thing, screen and desk item drawn, so it can crop each at full size
SPILL = []          # what spilled out of the container it was drawn in (filled while measuring)
_HOLD = []          # the containers open now: (x0, y0, x1, y1, tag, clipped), device pixels
_ROOM = {}          # id of an `inside` container's _HOLD entry -> (padding in device px, what was logged in it so far)
ROOM_PAD = 14           # the least room, in px at 1080p, between words and the edge of the container they are in

def _dev_box(ctx, x, y, w, h):
    pts = [ctx.user_to_device(px, py) for px, py in ((x, y), (x + w, y), (x, y + h), (x + w, y + h))]
    return min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)

def log_box(ctx, x, y, w, h, tag, words=False):
    """Tell the safe check that something the viewer must see whole occupies this box (in the current transform).
    Inside an `inside` container, a box that pokes out of it is also noted for the containment check; inside a
    `clip`, only words (words=True, set by `text`) are, since a picture cropped by its frame is on purpose."""
    if LOG is None or _BLEED:
        return
    b = _dev_box(ctx, x, y, w, h)
    if not words:                                   # a picture cropped by a clip only shows inside the clip
        for cx0, cy0, cx1, cy1, _, clipped in _HOLD:
            if clipped:
                b = (max(b[0], cx0), max(b[1], cy0), min(b[2], cx1), min(b[3], cy1))
        if b[2] <= b[0] or b[3] <= b[1]:
            return
    LOG.append(b + (tag,))
    tol = 2.0 * (RS if RS else 1.0)
    for h in _HOLD:
        cx0, cy0, cx1, cy1, ctag, clipped = h
        if clipped and (not words or b[2] <= cx0 or b[0] >= cx1 or b[3] <= cy0 or b[1] >= cy1):
            continue                                # a cropped picture, or words wholly hidden by the clip
        if b[0] < cx0 - tol or b[1] < cy0 - tol or b[2] > cx1 + tol or b[3] > cy1 + tol:
            SPILL.append(b + (tag, ctag))
            break
    _roomy(b, tag, words, tol)


def _roomy(b, tag, words, tol):
    """Inside the innermost `inside` container: words keep its padding from its edges, and nothing logged in it
    overlaps another thing logged in it, unless one holds the other (a label on its pill). Owner, 14 Dec: "make sure
    the texts inside containers ... are not invading other contents of the container, and they are not touching the
    borders. They have some padding.\""""
    for h in _HOLD[-1:]:                            # only what is drawn straight in it: the digits that roll inside a
        room = _ROOM.get(id(h))                     # counter's own clip belong to the counter, which checks as one box
        if room is None:
            return
        pad, seen = room
        cx0, cy0, cx1, cy1, ctag, _ = h
        pad = min(pad, 0.3 * (b[3] - b[1]))          # small print on a small plate needs less room than a title
        if words and pad > 0 and (b[0] < cx0 + pad - tol or b[1] < cy0 + pad - tol or b[2] > cx1 - pad + tol
                                  or b[3] > cy1 - pad + tol):
            if not (b[0] < cx0 - tol or b[1] < cy0 - tol or b[2] > cx1 + tol or b[3] > cy1 + tol):   # (spills: noted)
                SPILL.append(b + (tag, f'the padding of {ctag}'))
        for o in seen:
            ix = min(b[2], o[2]) - max(b[0], o[0])
            iy = min(b[3], o[3]) - max(b[1], o[1])
            if ix <= tol or iy <= tol:
                continue
            holds = lambda p, q: p[0] <= q[0] + tol and p[1] <= q[1] + tol and p[2] >= q[2] - tol and p[3] >= q[3] - tol
            if holds(o, b) or holds(b, o) or ix * iy >= 0.5 * min((b[2] - b[0]) * (b[3] - b[1]), (o[2] - o[0]) * (o[3] - o[1])):
                continue                            # one holds the other (a digit rolling out of its counter is still in it)
            SPILL.append(b + (tag, f'{o[4]} (overlap) in {ctag}'))
            break
        seen.append(b + (tag,))
        return

@contextmanager
def inside(ctx, x, y, w, h, tag='container', pad=None):
    """Everything drawn in this block belongs inside this box (a phone screen, a card, a bubble, a sign): the
    containment check reports text, or anything that logs itself, that pokes out of it, words closer than `pad`
    (px at 1080p, default ROOM_PAD) to its edges, and two things in it that overlap (a badge over a title).
    `with core.inside(ctx, *screen, 'phone screen'): ...`"""
    if LOG is None or _BLEED:
        yield
        return
    h_ = _dev_box(ctx, x, y, w, h) + (tag, False)
    _HOLD.append(h_)
    sx = math.hypot(*ctx.user_to_device_distance(1, 0))
    _ROOM[id(h_)] = ((ROOM_PAD if pad is None else pad) * sx, [])
    try:
        yield
    finally:
        _HOLD.pop()
        _ROOM.pop(id(h_), None)

@contextmanager
def bleed():
    """Things drawn inside `with bleed():` may cross the screen edge on purpose (backdrops, confetti, edge texture)."""
    global _BLEED
    _BLEED += 1
    try:
        yield
    finally:
        _BLEED -= 1


# ---------- type: glyph outlines read from the TTF, so text is identical on every machine ----------
FONTS = {
    'display': os.path.join(KIT, 'fonts/LilitaOne-Regular.ttf'),
    'text': os.path.join(KIT, 'fonts/DMSans-Bold.ttf'),
    'text-medium': os.path.join(KIT, 'fonts/DMSans-Medium.ttf'),
    'mono': os.path.join(KIT, 'fonts/DMMono-Medium.ttf'),
}

def add_font(name, path):
    """register a .ttf under a role name ('display', 'text', or one of your own)"""
    FONTS[name] = path
    _fonts.pop(name, None)


class VFont:
    """a font read from its .ttf: glyph outlines and widths, the same on every machine"""
    def __init__(self, path):
        self.f = TTFont(path)
        self.path = path
        self.gs = self.f.getGlyphSet()
        self.cmap = self.f.getBestCmap()
        self.upm = self.f['head'].unitsPerEm
        self.cap = getattr(self.f['OS/2'], 'sCapHeight', 0) or int(self.upm * 0.7)
        self.cache = {}
        self.gaps = set()       # the characters asked for that the font does not have

    def glyph(self, ch):
        """(outline, advance width) of one character"""
        if ch not in self.cache:
            name = self.cmap.get(ord(ch))
            if name is None and not ch.isspace():
                self.gaps.add(ch)
            name = name or self.cmap.get(ord('?')) or '.notdef'
            pen = DecomposingRecordingPen(self.gs)
            g = self.gs[name]
            g.draw(pen)
            self.cache[ch] = (pen.value, g.width)
        if ch in self.gaps:                                 # drawn as '?', every time: the check reports it where it shows
            MISSING.add((ch, os.path.basename(self.path)))
        return self.cache[ch]

    def width(self, s, size, track=0.0):
        """the width of a string at a cap height"""
        k = size / self.cap
        return sum(self.glyph(c)[1] for c in s) * k + track * size * max(0, len(s) - 1)


_fonts = {}
_files = {}
def font(name):
    """the VFont of a role name"""
    if name not in _fonts:
        path = FONTS[name]
        if path not in _files:                              # a file is read once, however often its role changes hands
            _files[path] = VFont(path)
        _fonts[name] = _files[path]
    return _fonts[name]


def _glyph_path(ctx, rec, k, ox, oy):
    P = lambda x, y: (ox + x * k, oy - y * k)
    for op, args in rec:
        if op == 'moveTo':
            ctx.move_to(*P(*args[0]))
        elif op == 'lineTo':
            ctx.line_to(*P(*args[0]))
        elif op == 'curveTo':
            pts = [P(*a) for a in args]
            ctx.curve_to(*pts[0], *pts[1], *pts[2])
        elif op == 'qCurveTo':                 # TrueType quadratic splines -> cubic curves
            if args[-1] is None:               # a contour with no on-curve point at all: it starts between two controls
                cs = list(args[:-1])
                start = ((cs[-1][0] + cs[0][0]) / 2, (cs[-1][1] + cs[0][1]) / 2)
                ctx.move_to(*P(*start))
                args = cs + [start]
            x0, y0 = ctx.get_current_point()
            pts = list(args)
            ctrls = pts[:-1]
            ons = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(ctrls, ctrls[1:])] + [pts[-1]]
            for c, e in zip(ctrls, ons):
                cx, cy = P(*c); ex, ey = P(*e)
                ctx.curve_to(x0 + 2 / 3 * (cx - x0), y0 + 2 / 3 * (cy - y0),
                             ex + 2 / 3 * (cx - ex), ey + 2 / 3 * (cy - ey), ex, ey)
                x0, y0 = ex, ey
            if not ctrls:
                ctx.line_to(*P(*pts[-1]))
        elif op in ('closePath', 'endPath'):
            ctx.close_path()


def text_w(s, size, fname='text', track=0.0):
    """the width of a string at this size"""
    return font(fname).width(s, size, track)

def fit_size(s, max_w, size, fname='text', track=0.0):
    """the size, shrunk if needed so that s is no wider than max_w"""
    w = text_w(s, size, fname, track)
    return size if w <= max_w else size * max_w / w

def text_path(ctx, s, x, y, size, fname='text', align='c', track=0.0, per_char=None):
    """Add the outline of one line to the current path. per_char(i, ch) -> (dx, dy, rotation, scale) animates letters."""
    f = font(fname)
    k = size / f.cap
    w = f.width(s, size, track)
    x -= w / 2 if align == 'c' else w if align == 'r' else 0
    cx = x
    for i, ch in enumerate(s):
        rec, adv = f.glyph(ch)
        aw = adv * k
        if per_char:
            dx, dy, rot, sc = per_char(i, ch)
            if sc > 0.001:
                ctx.save()
                ctx.translate(cx + aw / 2 + dx, y - size / 2 + dy)
                ctx.rotate(rot); ctx.scale(sc, sc)
                _glyph_path(ctx, rec, k, -aw / 2, size / 2)
                ctx.restore()
        else:
            _glyph_path(ctx, rec, k, cx, y)
        cx += aw + track * size
    return w

def text(ctx, s, x, y, size, fill, fname='text', align='c', track=0.0, per_char=None, shadow=None, outline=None):
    """One line of text. shadow=(dx, dy, colour): a hard offset copy. outline=(width, colour): a stroke behind the fill.
    Logs itself for the safe check. Returns the width."""
    def path(ox=0.0, oy=0.0):
        ctx.new_path()
        w = text_path(ctx, s, x + ox, y + oy, size, fname, align, track, per_char)
        if HAND['wobble'] > 0 and HAND['text'] > 0:
            wobble_path(ctx, HAND['wobble'] * HAND['text'] * min(1.0, size / 60), step=6.0, seed=zlib.crc32(s.encode('utf-8')) % 101)     # not hash(): that changes with every process
        return w
    if shadow:
        path(shadow[0], shadow[1])
        if outline:
            ctx.set_line_width(outline[0]); ctx.set_line_join(cairo.LINE_JOIN_ROUND); src(ctx, shadow[2]); ctx.stroke_preserve()
        src(ctx, shadow[2]); ctx.fill()
    w = path()
    if outline:
        ctx.set_line_width(outline[0]); ctx.set_line_join(cairo.LINE_JOIN_ROUND); src(ctx, outline[1]); ctx.stroke_preserve()
    if LOG is not None and not _BLEED and s.strip() and fill[3] > 0.2:
        ctx.save(); ctx.identity_matrix()           # measure in device space: rotated words log their real box,
        x0, y0, x1, y1 = ctx.fill_extents()         # not the box of their box
        log_box(ctx, x0, y0, x1 - x0, y1 - y0, s, words=True)
        ctx.restore()
    src(ctx, fill); ctx.fill()
    return w

def wrap(s, max_w, size, fname='text', track=0.0):
    """break s into lines no wider than max_w"""
    lines, cur = [], ''
    for word in s.split():
        trial = (cur + ' ' + word).strip()
        if cur and text_w(trial, size, fname, track) > max_w:
            lines.append(cur); cur = word
        else:
            cur = trial
    return lines + [cur] if cur else lines


# ---------- containers: text INSIDE something is laid out, never placed by hand ----------
PAD = 0.6           # padding around text in a container, in cap heights, on every side

def ink_box(ctx, s, size, fname='text'):
    """the box (x0, y0, x1, y1) the letters of s actually cover, set centred on (0, 0) as a baseline: for centring a
    short word or a symbol ($, +, a digit) on its own ink, where the cap height guess is off"""
    ctx.save(); ctx.identity_matrix(); ctx.new_path()
    text_path(ctx, s, 0, 0, size, fname, 'c')
    b = ctx.path_extents()
    ctx.new_path(); ctx.restore()
    return b


def text_mid(ctx, s, x, y, size, fill, fname='text', **kw):
    """one word or symbol drawn with the middle of its ink exactly on (x, y): an eye, a badge, a stamp"""
    x0, y0, x1, y1 = ink_box(ctx, s, size, fname)
    return text(ctx, s, x - (x0 + x1) / 2, y - (y0 + y1) / 2, size, fill, fname, 'c', **kw)


def text_box(ctx, s, x, y, w, h, size, fill, fname='text', align='c', pad=PAD, **kw):
    """One line inside the box x, y, w, h: shrunk until it fits with padding, centred on its cap height. Returns the size used."""
    tw = text_w(s, 1.0, fname, kw.get('track', 0.0))
    k = min(size, w / (tw + 2 * pad) if tw > 0 else size, h / (1.0 + 2 * pad))
    tx = x + w / 2 if align == 'c' else x + pad * k if align == 'l' else x + w - pad * k
    text(ctx, s, tx, y + h / 2 + k / 2, k, fill, fname, align, **kw)
    return k

def text_lines(ctx, lines, x, y, w, h, size, fill, fname='text', align='c', pad=PAD, gap=0.75, fills=None, **kw):
    """Several lines inside the box, as one block centred in it; all shrunk together until the block fits.
    lines may be a string (it is wrapped). fills: one colour per line, to highlight one. Returns the size used."""
    track = kw.get('track', 0.0)
    if isinstance(lines, str):
        k = size
        for _ in range(12):
            ls = wrap(lines, w - 2 * pad * k, k, fname, track)
            if len(ls) * k + (len(ls) - 1) * gap * k + 2 * pad * k <= h or k < 8:
                break
            k *= 0.92
        lines, size = ls, k
    n = len(lines)
    widest = max(text_w(l, 1.0, fname, track) for l in lines) or 1.0
    k = min(size, w / (widest + 2 * pad), h / (n + (n - 1) * gap + 2 * pad))
    block = n * k + (n - 1) * gap * k
    top = y + (h - block) / 2
    tx = x + w / 2 if align == 'c' else x + pad * k if align == 'l' else x + w - pad * k
    for i, l in enumerate(lines):
        text(ctx, l, tx, top + i * (1 + gap) * k + k, k, fills[i] if fills else fill, fname, align, **kw)
    return k

def pill_size(s, size, fname='text', pad=PAD):
    """(w, h) of a pill that holds s at this size"""
    return text_w(s, size, fname) + 2 * (pad + 0.35) * size, size * (1 + 2 * pad)


# ---------- shapes: each *_path adds to the current path; the caller fills or strokes ----------
def rrect(ctx, x, y, w, h, r):
    """path: a rounded rectangle"""
    r = max(0.0, min(r, w / 2, h / 2))
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()

def oval(ctx, x, y, rx, ry):
    """path: an ellipse"""
    ctx.save(); ctx.translate(x, y); ctx.scale(max(rx, 1e-3), max(ry, 1e-3))
    ctx.new_sub_path(); ctx.arc(0, 0, 1, 0, TAU); ctx.close_path(); ctx.restore()

def poly(ctx, pts):
    """path: a closed polygon through pts"""
    ctx.new_sub_path()
    for i, (px, py) in enumerate(pts):
        (ctx.move_to if i == 0 else ctx.line_to)(px, py)
    ctx.close_path()

def star_path(ctx, x, y, r_out, r_in, n=5, rot=-math.pi / 2):
    """path: a star with n points"""
    poly(ctx, [(x + (r_out if i % 2 == 0 else r_in) * math.cos(rot + i * math.pi / n),
                y + (r_out if i % 2 == 0 else r_in) * math.sin(rot + i * math.pi / n)) for i in range(n * 2)])

def heart_path(ctx, x, y, s):
    """path: a heart"""
    ctx.new_sub_path()
    ctx.move_to(x, y + s * 0.9)
    ctx.curve_to(x - s * 1.6, y - s * 0.2, x - s * 0.7, y - s * 1.3, x, y - s * 0.45)
    ctx.curve_to(x + s * 0.7, y - s * 1.3, x + s * 1.6, y - s * 0.2, x, y + s * 0.9)
    ctx.close_path()

def fill(ctx, col):
    """fill the current path with a colour"""
    src(ctx, col); ctx.fill()

def stroke(ctx, col, lw, cap_round=True):
    """stroke the current path with round joins"""
    ctx.set_line_width(lw)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND if cap_round else cairo.LINE_CAP_BUTT)
    src(ctx, col); ctx.stroke()

def rect(ctx, x, y, w, h, col, r=0.0):
    """a filled rectangle (r rounds its corners)"""
    ctx.new_path(); rrect(ctx, x, y, w, h, r); fill(ctx, col)

def circle(ctx, x, y, r, col):
    """a filled circle"""
    ctx.new_path(); ctx.arc(x, y, max(r, 0), 0, TAU); fill(ctx, col)

def line(ctx, pts, col, lw):
    """a stroked line through pts"""
    ctx.new_path()
    for i, (px, py) in enumerate(pts):
        (ctx.move_to if i == 0 else ctx.line_to)(px, py)
    stroke(ctx, col, lw)

def lgrad(x0, y0, x1, y1, stops):
    """a linear gradient from (offset, colour) stops, for ctx.set_source"""
    g = cairo.LinearGradient(x0, y0, x1, y1)
    for o, c in stops:
        g.add_color_stop_rgba(o, *c)
    return g

def soft_shadow(ctx, x, y, rx, ry, a=0.25):
    """a contact shadow on the ground: a soft ellipse"""
    ctx.save(); ctx.translate(x, y); ctx.scale(max(rx, 1e-3), max(ry, 1e-3))
    g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
    g.add_color_stop_rgba(0, 0, 0, 0, a); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.set_source(g); ctx.arc(0, 0, 1, 0, TAU); ctx.fill(); ctx.restore()


_images = {}
def image(ctx, path, x, y, w, h, fit='contain', tag='image'):
    """a PNG file drawn into the box x, y, w, h. fit 'contain': all of it, centred; 'cover': fills the box, cropped"""
    if path not in _images:
        _images[path] = cairo.ImageSurface.create_from_png(path)
    img = _images[path]
    iw, ih = img.get_width(), img.get_height()
    k = (min if fit == 'contain' else max)(w / iw, h / ih)
    ctx.save()
    ctx.rectangle(x, y, w, h); ctx.clip()
    ctx.translate(x + (w - iw * k) / 2, y + (h - ih * k) / 2); ctx.scale(k, k)
    ctx.set_source_surface(img, 0, 0); ctx.get_source().set_filter(cairo.FILTER_BEST)
    ctx.paint(); ctx.restore()
    log_box(ctx, x, y, w, h, tag)


# ---------- transforms and fades ----------
@contextmanager
def at(ctx, x, y, scale=1.0, rot=0.0, sx=None, sy=None):
    """draw inside a local frame: origin at x, y, scaled and rotated about it"""
    ctx.save()
    ctx.translate(x, y)
    if rot:
        ctx.rotate(rot)
    ctx.scale(max(sx if sx is not None else scale, 1e-4), max(sy if sy is not None else scale, 1e-4))
    try:
        yield
    finally:
        ctx.restore()

@contextmanager
def clip(ctx, path_fn):
    """draw only inside a shape: `with clip(ctx, path_fn): ...`. It is a container too: text cut by its edge is
    reported by the containment check (text wholly outside it is hidden, and fine)."""
    ctx.save(); ctx.new_path(); path_fn()
    held = LOG is not None and not _BLEED
    if held:
        x0, y0, x1, y1 = ctx.path_extents()
        _HOLD.append(_dev_box(ctx, x0, y0, x1 - x0, y1 - y0) + ('a clipped shape', True))
    ctx.clip()
    try:
        yield
    finally:
        if held:
            _HOLD.pop()
        ctx.restore()

def group(ctx, fn, a=1.0):
    """draw fn() as ONE thing with opacity a (fades a whole object, not each of its shapes)"""
    if a <= 0.004:
        return
    if a >= 0.996:
        fn(); return
    ctx.push_group(); fn(); ctx.pop_group_to_source(); ctx.paint_with_alpha(a)


def focus(ctx, x, y, r, what):
    """note a place worth a close look (a hand, a held thing, a screen) for motionkit.sense; free when not looking"""
    if FOCUS is None:
        return
    dx, dy = ctx.user_to_device(x, y)
    dr = abs(ctx.user_to_device_distance(r, 0)[0]) + abs(ctx.user_to_device_distance(0, r)[1])
    FOCUS.append((dx, dy, dr / 2, what))
