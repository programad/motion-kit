"""A person at a desk, in one 3D frame: desk, chair, monitor, laptop, keyboard, mouse, mug and phone are placed
around the seated body and drawn with the SAME camera as the person (yaw and pitch), so what they use faces them,
what they touch is under their hands, and what stands on the desk stands on its top.

    from motionkit import workdesk as WD
    r = WD.draw(ctx, x, floor_y, height, build='pop-sam', view='three-quarter', device='monitor',
                items=('mug',), screen=lambda sc, w, h: ..., t=t)
    r.rig, r.screen (four corners), r.head (box), r.report()  -> problems as strings

    python -m motionkit.workdesk --sheet out/workdesk.png       # every view x device, with the checks
    python -m motionkit.workdesk --grips out/grips.png          # every held thing at every angle
    python -m motionkit.workdesk --check                         # the checks alone

Why one frame (docs/postmortems/2026-12-11-desk-monitor-grip.md): drawn as flat 2D, a monitor faced the camera with
the person beside it, its stand crossed the screen, the desk was a line, and a turn faked in strips shimmered. Here:

* Sizes come from the body part that uses the thing (SIZES): the desk top is where the forearms rest when typing,
  the seat is the knee's height, the screen's middle is a little under the eyes at about an arm's length, and a mug,
  a can, a bottle or a phone is sized by the hand. A real-world table (REAL_CM) is kept beside them to check ratios.
* One camera: points are (f, s, y) in the person's own frame (f forward, s to their right, y down, in head units)
  and projected exactly like figure.Rig.proj with the person's yaw and the camera's pitch. The views are named in
  VIEWS (front, three-quarter, side, over-shoulder, behind); any yaw works.
* Layer order is decided from ONE 3D model (motionkit/occlude.py): every piece (legs, torso, head, each upper arm and
  forearm, seat, seat sides, chair post, backrest, base, desk top, legs and panel, keyboard or laptop and lid,
  monitor, stand, things on the desk, the held thing) has volumes (boxes, capsules, elliptic slabs); a ray from each
  sample point toward the lens says which pieces hide it, and those are drawn after it. A piece that both hides and
  is hidden by another (the torso behind the desk's edge and in front of a far elbow) is cut in two at the desk
  top's height. `check` also fails any body part passing through furniture, a stand foot past the desk's edge, a
  laptop off real ratios (16:10, lid as deep as the base, open 95-120 degrees) and a typing upper arm that does not
  hang at the side.
* A screen is mapped with ONE affine matrix (the camera is orthographic, like the people), so a picture on it never
  shimmers; `screen=` draws the film's picture in the screen's own flat box.
"""
import math
from contextlib import contextmanager
import cairo
import numpy as np
from . import core as C
from . import look
from . import figure as F
from . import occlude as O
from . import hands as HD

# ------------------------------------------------------------------------------------------------- sizes
REAL_CM = {          # real-world sizes (cm) for an adult of 170 cm, for the ratio checks and the doc
    'person': 170, 'hand': 19, 'desk_h': 74, 'desk_d': 70, 'desk_w': 140, 'seat_h': 46, 'chair_back': 50,
    'monitor_w': 53, 'monitor_h': 30, 'eye_to_screen': 65, 'keyboard_w': 44, 'keyboard_d': 14, 'mouse': 11,
    'laptop_w': 32, 'laptop_d': 22, 'mug_h': 9.5, 'mug_d': 8.2, 'can_h': 12.2, 'can_d': 6.6, 'bottle_h': 22,
    'bottle_d': 6.6, 'phone_h': 15, 'phone_w': 7.2,
}
# things held in the hand are sized by the hand (its length, wrist to fingertips): the same mug on the desk and in
# the hand. Real ratios (REAL_CM / hand: a mug 0.50 x 0.43) times 1.1: the hand is drawn at real proportions
# (motionkit.hands) since 13 Dec; the old mitten needed 1.4, or a mug disappeared inside the fist
BY_HAND = {'mug': (0.55, 0.48), 'can': (0.71, 0.38), 'bottle': (1.27, 0.38), 'phone': (0.87, 0.42),
           'pen': (0.84, 0.05), 'laptop': (1.75, 1.20), 'mouse': (0.58, 0.32), 'keyboard': (2.3, 0.72)}

CHEAT_MAX = 35      # degrees a screen may turn off the eye line and still be read

VIEWS = {            # the person's yaw (90 faces the lens) and the camera's pitch (degrees down) for each named view
    'front': (90, 16), 'three-quarter': (48, 14), 'side': (8, 10), 'three-quarter-back': (-40, 16),
    'over-shoulder': (-62, 20), 'behind': (-90, 18), 'low-side': (15, 4),
    # one shot with a three-quarter face AND the screen: the monitor cheated CHEAT_MAX toward the lens (VIEW_CHEAT)
    'face-and-screen': (18, 12),
}
VIEW_CHEAT = {'face-and-screen': -35}


def cm(st):
    """head units per centimetre for this build (its stature is 170 cm)"""
    return F.stature(st) / REAL_CM['person']


def _st(build):
    return F.STYLES[build] if isinstance(build, str) else build


# typing: the upper arm hangs nearly straight down from the shoulder at the body's side, the elbow bent about a right
# angle, the forearms turned in toward the keys (owner, 11 Dec: "The elbow is in front of the torso. That makes no
# sense in this angle"): the old pose reached far forward and the upper arm ran across the chest in a side view.
# A laptop's keys are narrower than a keyboard's, so the forearms turn in further.
TYPING = {'monitor': dict(flex=12, abd=0, elbow=80, twist=14), 'laptop': dict(flex=12, abd=0, elbow=80, twist=20)}


def posed(st, pose='sit-type', yaw=90.0, device='monitor'):
    """the named seated pose with the typing arms for this device (both hands on the keys)"""
    d = F.named(pose, st, yaw=yaw)
    if pose == 'sit-type':
        arm = dict(TYPING.get(device, TYPING['monitor']))
        if device == 'laptop':
            arm['twist'] = _laptop_twist(st)
        for nm in ('armR', 'armL'):
            d[nm] = {**d[nm], **arm}
        d['handR'] = d['handL'] = 'type'
    return d


_TWIST = {}


def _laptop_twist(st):
    """the forearms' inward turn that brings both hands onto a laptop about as wide as the shoulders: a wide or
    round build (elbows far out) turns its forearms in more, so the laptop keeps a real size beside the body"""
    key = id(st)
    if key not in _TWIST:
        hand = st['build']['hand']
        tw = 50
        for tw in (20, 30, 40, 50):
            d = F.named('sit-type', st, yaw=90.0)
            for nm in ('armR', 'armL'):
                d[nm] = {**d[nm], **TYPING['laptop'], 'twist': tw}
            J = F.Rig(st, d, 1.0).J
            if 2 * abs(J['handR'][1]) + hand * 0.8 <= 2 * abs(J['shR'][1]):
                break
        _TWIST[key] = tw
    return _TWIST[key]


_REAR = {}


def body_rear(st, pose='sit-type', device='monitor'):
    """how far back the drawn body reaches (f, head units) at each height y, measured on its own side-view
    silhouette (legs and torso, no hair, no arms): {y rounded to 0.02: rear f}. What is drawn is what a chair's back
    must clear, so it is measured, not modelled."""
    key = (id(st), pose, device)
    if key in _REAR:
        return _REAR[key]
    H = 600
    k = H / F.stature(st)
    surf = cairo.ImageSurface(cairo.FORMAT_A8, 1200, 760)
    ctx = cairo.Context(surf)
    x0, y0 = 500, 720
    d = posed(st, pose, 0.0, device)
    d['pitch'] = 0
    keep, C.FOCUS = C.FOCUS, None
    rig = F.person(cairo.Context(cairo.ImageSurface(cairo.FORMAT_A8, 4, 4)), x0, y0, H, st, d, yaw=0.0)
    F.draw(ctx, rig, F.EXPR['neutral'], only={1, 2})
    C.FOCUS = keep
    surf.flush()
    data, stride = surf.get_data(), surf.get_stride()
    out = {}
    for row in range(760):
        line = data[row * stride: row * stride + 1200]
        xs = [i for i in range(0, 1200, 2) if line[i] > 40]
        if xs:
            y = round((row - y0) / k / 0.02) * 0.02
            out[y] = min(out.get(y, 9.0), (xs[0] - x0) / k)
    _REAR[key] = out
    return out


def layout(build='pop', device='monitor', pose='sit-type', items=('mug',), cheat=0.0):
    """Where everything stands around this body, in its own frame (f, s, y) in head units (y up is negative).
    Derived from the solved seated rig, so it fits every build: returns a dict of boxes and points."""
    st = _st(build)
    B = st['build']
    u = cm(st)
    rig = F.Rig(st, posed(st, pose, 90.0, device), 1.0)
    J = rig.J
    hand = B['hand']
    E, W, Hd = J['elbowR'], J['wristR'], J['handR']
    L = {}
    # keyboard (or the laptop's base) under the hands; the desk top under that, where the forearms rest
    if device == 'laptop':
        # a real laptop: the base about 32 x 22 cm, the lid as tall as the base is deep (a 16:10 screen in it), open
        # about 105 degrees (owner, 11 Dec: "This laptop is too short ... The proportions of a laptop are wrong": a
        # base stretched to the hands' span kept its depth and lid, so it came out wide and low)
        # as wide as the hands' span, but never much wider than the shoulders (a real one is about 0.8 of them)
        lw = min(max(BY_HAND['laptop'][0] * hand, 2 * abs(Hd[1]) + hand * 0.8),
                 max(BY_HAND['laptop'][0] * hand, 2.2 * abs(J['shR'][1])))
        ld = lw * REAL_CM['laptop_d'] / REAL_CM['laptop_w']
        kb_t = 0.055 * hand
        L['laptop'] = dict(f=Hd[0] + ld * 0.12, s=0.0, w=lw, d=ld, t=kb_t)
    else:
        kw = max(BY_HAND['keyboard'][0] * hand, 2 * abs(Hd[1]) + hand * 1.6)
        kd = BY_HAND['keyboard'][1] * hand * 0.62
        kb_t = 0.07 * hand
        L['keyboard'] = dict(f=Hd[0] + kd * 0.1, s=0.0, w=kw, d=kd, t=kb_t)
    top = Hd[2] + B['wWrist'] * 0.45 + kb_t          # the desk's top surface (y): the hands rest on the keys
    near = E[0] + 0.35 * (W[0] - E[0])               # the edge the person sits at: under the forearms
    # and clear of the belly: a desk edge at the body's front would cut into it from the side
    front_ = max((v.cf + v.a for v in body_vols(rig)['torso'] if v.y0 - 0.3 <= top <= v.y1 + 0.3), default=0.0)
    kb_ = L.get('keyboard') or L.get('laptop')
    near = min(max(near, front_ + 0.3 * B['hand'] + 0.05), kb_['f'] - kb_['d'] / 2 - 0.03)
    depth = max(REAL_CM['desk_d'] * u, (Hd[0] - near) + hand * 2.6)
    kbw = (L.get('keyboard') or L.get('laptop'))['w']
    # wide enough for the arms' span and for a mug and a phone on each side of the keys (a small build too)
    width = max(REAL_CM['desk_w'] * u, 2 * (B['shW'] + B['upper'] + B['fore']) * 1.05,
                kbw + 2 * (BY_HAND['mug'][1] + BY_HAND['phone'][0] * 0.6) * hand + 0.6 * hand)
    L['desk'] = dict(near=near, far=near + depth, half=width / 2, top=top, slab=0.035 * F.stature(st), floor=0.0)
    # the chair: a seat under the thighs, its top touching them; a backrest just behind the drawn back, as wide as
    # the back, from a little over the seat to the shoulder blades; a post on the chair's centre line joins them
    # (owner, 11 Dec: "the chair back cuts through his back"; "The chair back connector to the chair seat is not
    # horizontally centered, and it is passing the limits of the seat")
    seat_top = J['hipR'][2] + B['wThigh'] * 0.5
    sh_y = J['shR'][2]
    bk_top = sh_y + B['torso'] * 0.2
    bk_bot = seat_top - B['torso'] * 0.2
    rear = body_rear(st, pose, device)
    rr = [f for y, f in rear.items() if bk_top - 0.05 <= y <= bk_bot + 0.05]
    gap = 0.04
    bk_f1 = (min(rr) if rr else -0.5) - gap                 # the backrest's front face
    bk_t = 0.1
    seat_half = B['hipW'] + B['wThigh'] * 0.75
    # the seat runs from under the backrest to a hand short of the knees (a real seat is about 45 cm deep for a 55 cm
    # thigh), so the thighs are seen lying on it, not standing in front of it (owner, 11 Dec)
    L['chair'] = dict(f0=bk_f1 - bk_t, f1=J['hipR'][0] + B['thigh'] * 0.8, half=seat_half, top=seat_top,
                      th=0.13, back_top=bk_top, back_bot=bk_bot, back_f0=bk_f1 - bk_t, back_f1=bk_f1,
                      back_half=seat_half * 0.86, post=0.07)
    # the screen: its middle a little under the eyes, about 1.25 arm's lengths in front of them, facing the person
    head = J['headC']
    eye_y = head[2] + B['headRy'] * 0.1
    arm = B['upper'] + B['fore'] + hand
    if device == 'monitor':
        mw, mh = REAL_CM['monitor_w'] * u, REAL_CM['monitor_h'] * u
        mw = max(mw, 2.2 * hand * 1.7)
        mh = mw * 0.5625
        cy = eye_y + mh * 0.28
        if cy + mh / 2 > top - 0.12 * mh:            # the screen's bottom clears the desk on its stand
            cy = top - 0.12 * mh - mh / 2
        # cheat (degrees, at most CHEAT_MAX): the screen turned off the eye line toward the lens, as a person can
        # still read a screen 30 degrees off; it lets one shot show a three-quarter face and the screen
        M = dict(f=head[0] + 1.25 * arm, s=0.0, w=mw, h=mh, cy=cy, t=0.035 * mw, bezel=0.03 * mw, rot=math.radians(cheat))
        # the whole stand stands on the top, inside its edges, whatever the turn (owner, 11 Dec: "the monitor stand
        # is trespassing the limits of the table")
        Dk = L['desk']
        m = 0.05 * (Dk['far'] - Dk['near'])
        cs_ = stand_corners(M)
        Dk['far'] = max(Dk['far'], max(q[0] for q in cs_) + m)
        Dk['half'] = max(Dk['half'], max(abs(q[1]) for q in cs_) + m)
        L['monitor'] = M
    else:
        lp = L['laptop']
        L['lid'] = dict(f=lp['f'] + lp['d'] / 2, w=lp['w'], h=lp['d'] * 0.98, open=105)
    # things on the desk beside the hands (the right-hand side), each on the top
    spots = {'mug': (0.9, 0.55), 'phone': (-0.95, 0.35), 'mouse': (0.75, 0.15), 'can': (-0.8, 0.6), 'bottle': (0.95, 0.8)}
    L['items'] = {}
    for it in items:
        if it not in spots:
            continue
        sx, fy = spots[it]
        ri = BY_HAND.get(it, (0, 0.5))[1] * hand / 2
        s_ = max(abs(Hd[1]) + hand * (1.4 if it != 'mouse' else 1.0), kbw / 2 + ri + 0.15 * hand) * (1 if sx > 0 else -1)
        lim = width / 2 - ri - 0.04 * width              # stand inside the top's edge, whatever the build
        s_ = max(-lim, min(lim, s_))
        f_ = near + depth * (0.18 + 0.32 * fy)
        L['items'][it] = dict(f=f_, s=s_, y=top)
    L['eye'] = (head[0] + B['headRy'] * 0.4, 0.0, eye_y)
    L['head'] = head
    L['reach'] = arm
    return L


def D_in(D, q, margin=0.0):
    """True when the point (f, s) lies on the desk top, at least margin inside its edges"""
    return D['near'] + margin <= q[0] <= D['far'] - margin and abs(q[1]) <= D['half'] - margin


def stand_corners(M):
    """the four corners (f, s) of a monitor's foot plate on the desk, after the screen's turn"""
    f1 = M['f'] + M['t']
    foot_f = f1 + M['w'] * 0.11
    f0_, f1_ = foot_f - M['w'] * 0.16, foot_f + M['w'] * 0.1
    s0_, s1_ = -M['w'] * 0.17, M['w'] * 0.17
    pv = (M['f'] + M['t'] / 2, 0.0)
    rot = M.get('rot', 0.0)
    return [turn_about((a, b, 0.0), rot, pv)[:2] for a in (f0_, f1_) for b in (s0_, s1_)]


# ------------------------------------------------------------------------------------------------- the camera
class Cam:
    """The person's camera: yaw (90 faces the lens), pitch (degrees, looking down), scale k (px per head unit) and
    the screen point (x, y) of the person's ground point. proj((f, s, y)) -> (x, y, depth), depth grows toward the
    lens: the same map as figure.Rig.proj."""

    def __init__(self, x, y, k, yaw, pitch):
        self.x, self.y, self.k, self.yaw, self.pitch = x, y, k, yaw, pitch
        th, ph = math.radians(yaw), math.radians(pitch)
        self.ct, self.st, self.cp, self.sp = math.cos(th), math.sin(th), math.cos(ph), math.sin(ph)
        self.V = (self.st * self.cp, self.ct * self.cp, -self.sp)       # toward the lens, in the person's frame

    def proj(self, q):
        """a point of the person's frame to (x, y, depth) on the screen"""
        x = q[0] * self.ct - q[1] * self.st
        d = q[0] * self.st + q[1] * self.ct
        return (self.x + x * self.k, self.y + (q[2] * self.cp + d * self.sp) * self.k, d * self.cp - q[2] * self.sp)

    def p2(self, q):
        """a point of the person's frame to (x, y) on the screen"""
        return self.proj(q)[:2]

    def depth(self, q):
        """how near the lens a point is (larger is nearer)"""
        return self.proj(q)[2]

    def faces(self, n):
        """how square a surface with outward normal n is to the lens: > 0 seen, < 0 turned away"""
        return n[0] * self.V[0] + n[1] * self.V[1] + n[2] * self.V[2]


# ------------------------------------------------------------------------------------------------- drawing parts
def _poly(ctx, pts):
    ctx.new_path(); ctx.move_to(*pts[0]); [ctx.line_to(*p) for p in pts[1:]]; ctx.close_path()


def _lit(col, n, cam):
    """a face's colour: the top lightest, faces toward the light (upper left of the picture) lighter"""
    s = look.S()
    up = -n[2]
    lx = cam.p2((n[0], n[1], n[2]))
    side = (lx[0] - cam.x) / cam.k                   # the normal's direction on screen: left is lit
    k = 0.10 * up - 0.10 * side
    return C.mixc(col, s.paper, k) if k > 0 else C.mixc(col, s.ink, -k)


def turn_about(q, rot, pivot):
    """a point (f, s, y) turned by rot (radians, toward +s) about a vertical axis through pivot (f, s)"""
    if not rot:
        return q
    c, s_ = math.cos(rot), math.sin(rot)
    df, ds = q[0] - pivot[0], q[1] - pivot[1]
    return (pivot[0] + df * c - ds * s_, pivot[1] + df * s_ + ds * c, q[2])


def box(ctx, cam, f0, f1, s0, s1, y0, y1, col, faces=None, lw=None, rot=0.0, pivot=(0.0, 0.0)):
    """a box in the person's frame (f0..f1, s0..s1, y0 top..y1 bottom), turned by rot about a vertical axis
    through pivot, its seen faces shaded. Returns {face: corners on screen} for the faces drawn ('top', 'front'
    (-f, toward the person), 'back', 'left', 'right')."""
    c = lambda f, s_, y: cam.p2(turn_about((f, s_, y), rot, pivot))
    F_ = {
        'top': ((0, 0, -1), [(f0, s0, y0), (f1, s0, y0), (f1, s1, y0), (f0, s1, y0)]),
        'bottom': ((0, 0, 1), [(f0, s0, y1), (f0, s1, y1), (f1, s1, y1), (f1, s0, y1)]),
        'front': ((-1, 0, 0), [(f0, s0, y0), (f0, s1, y0), (f0, s1, y1), (f0, s0, y1)]),
        'back': ((1, 0, 0), [(f1, s0, y0), (f1, s0, y1), (f1, s1, y1), (f1, s1, y0)]),
        'left': ((0, -1, 0), [(f0, s0, y0), (f0, s0, y1), (f1, s0, y1), (f1, s0, y0)]),
        'right': ((0, 1, 0), [(f0, s1, y0), (f1, s1, y0), (f1, s1, y1), (f0, s1, y1)]),
    }
    out = {}
    for name, (n, q) in F_.items():
        if faces is not None and name not in faces:
            continue
        n = turn_about(n, rot, (0.0, 0.0))
        if cam.faces(n) <= 1e-4:
            continue
        pts = [c(*p) for p in q]
        look.block(ctx, lambda pts=pts: _poly(ctx, pts), _lit(col, n, cam), shadow=False, lw=lw)
        out[name] = pts
    return out


def _ellipse(ctx, cx, cy, rx, ry):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(max(rx, 1e-3), max(ry, 1e-3)); ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()


def cylinder(ctx, cam, f, s_, y_bottom, r, h, col, top_col=None, lw=None, taper=1.0):
    """an upright cylinder standing on (f, s_, y_bottom), radius r, height h (head units); taper < 1 narrows the top.
    Returns its outline box on screen (x, y, w, h) and the top ellipse (cx, cy, rx, ry)."""
    b = cam.p2((f, s_, y_bottom))
    t = cam.p2((f, s_, y_bottom - h))
    rx, ry = r * cam.k, r * cam.k * cam.sp
    rt = rx * taper

    def body():
        ctx.new_path()
        ctx.move_to(t[0] - rt, t[1])
        ctx.line_to(b[0] - rx, b[1])
        ctx.save(); ctx.translate(*b); ctx.scale(rx, max(ry, 1e-3)); ctx.arc_negative(0, 0, 1, math.pi, 0); ctx.restore()
        ctx.line_to(t[0] + rt, t[1])
        ctx.save(); ctx.translate(*t); ctx.scale(rt, max(ry * taper, 1e-3)); ctx.arc_negative(0, 0, 1, 0, math.pi); ctx.restore()
        ctx.close_path()
    look.block(ctx, body, col, shadow=False, lw=lw)
    # a soft round shading across the body: light on the left, dark on the right
    with C.clip(ctx, body):
        s = look.S()
        ctx.set_source(C.lgrad(b[0] - rx, 0, b[0] + rx, 0, [(0, C.alpha(s.paper, 0.22)), (0.35, C.alpha(s.paper, 0.0)),
                                                         (1, C.alpha(s.ink, 0.22))]))
        ctx.paint()
    if cam.sp > 0.02:
        look.block(ctx, lambda: _ellipse(ctx, t[0], t[1], rt, ry * taper), top_col or C.mixc(col, look.S().paper, 0.15), shadow=False, lw=lw)
    return (b[0] - rx, t[1] - ry, 2 * rx, b[1] - t[1] + 2 * ry), (t[0], t[1], rt, ry * taper)


def _tone(name):
    from . import scenes
    return scenes.tone(name)


@contextmanager
def on_face(ctx, cam, tl, tr, bl, w, h):
    """draw in a flat box (0, 0, w, h) laid on the 3D rectangle with corners tl, tr, bl (person's frame): one affine
    map, clipped to the face. The camera is orthographic, so this is exact and never shimmers."""
    a, b, c = cam.p2(tl), cam.p2(tr), cam.p2(bl)
    d = (b[0] + c[0] - a[0], b[1] + c[1] - a[1])
    ctx.save()
    _poly(ctx, [a, b, d, c]); ctx.clip()
    ctx.transform(cairo.Matrix((b[0] - a[0]) / w, (b[1] - a[1]) / w, (c[0] - a[0]) / h, (c[1] - a[1]) / h, a[0], a[1]))
    try:
        yield ctx
    finally:
        ctx.restore()


# ------------------------------------------------------------------------------------------------- the pieces
# Every piece is (name, fn, volumes): fn draws it, the volumes (motionkit.occlude) are what it can hide things with
# and where it can be hidden. The draw order comes from them (draw()), never from a list written by hand.
def _desk_parts(cam, L, col):
    """the desk as pieces: the top slab, four legs and a modesty panel"""
    D = L['desk']
    s = look.S()
    wood = col
    leg = C.mixc(wood, s.ink, 0.18)
    parts = []
    lt = 0.06 * (D['far'] - D['near'])
    ins = 0.15 * lt                                     # the legs stand at the corners, just inside the top's edge
    yt, yb = D['top'], D['top'] + D['slab']
    n = 0
    for fs in ((D['near'] + ins, D['near'] + ins + lt), (D['far'] - ins - lt, D['far'] - ins)):
        for ss in ((-D['half'] + ins, -D['half'] + ins + lt), (D['half'] - ins - lt, D['half'] - ins)):
            parts.append((f'desk-leg{n}', lambda ctx, fs=fs, ss=ss: box(ctx, cam, fs[0], fs[1], ss[0], ss[1], yb, D['floor'], leg),
                          [O.box(fs[0], fs[1], ss[0], ss[1], yb, D['floor'])]))
            n += 1
    # a modesty panel at the far side, set between the two far legs and nearly flush with their outer faces: no leg
    # stands out in front of it (owner, 11 Dec: "the geometry of the table is wrong")
    pf1 = D['far'] - ins - lt * 0.2
    pf0 = pf1 - lt * 0.35
    py1 = yb + (D['floor'] - yb) * 0.6
    ps = D['half'] - ins - lt
    parts.append(('desk-panel', lambda ctx: box(ctx, cam, pf0, pf1, -ps, ps, yb, py1, C.mixc(wood, s.ink, 0.08)),
                  [O.box(pf0, pf1, -ps, ps, yb, py1)]))
    parts.append(('desk-top', lambda ctx: box(ctx, cam, D['near'], D['far'], -D['half'], D['half'], yt, yb, wood),
                  [O.box(D['near'], D['far'], -D['half'], D['half'], yt, yb)]))
    return parts


def _chair_parts(cam, L, col):
    """the chair as pieces, one model in the person's frame: a five-star base on castors and a column under the
    seat's middle; the seat (its top, and its sides apart, so legs can rest on the one and hang behind the other);
    a backrest just behind the back; a post on the centre line from under the seat's rear up into the backrest"""
    Ch = L['chair']
    s = look.S()
    metal = C.mixc(s.ink, s.muted, 0.25)
    cush = C.mixc(col, s.ink, 0.08)
    th = Ch['th']
    f0, f1, hw, yt = Ch['f0'], Ch['f1'], Ch['half'], Ch['top']
    yb = yt + th
    cf = (f0 + f1) / 2
    rr = (f1 - f0) * 0.62
    parts = []

    def base(ctx):
        for i in range(5):
            a = math.radians(Ch.get('spin', BASE_SPIN) + 72 * i)
            e = (cf + rr * math.cos(a), rr * math.sin(a), -0.05)
            C.line(ctx, [cam.p2((cf, 0, -0.08)), cam.p2(e)], metal, max(2, 0.06 * cam.k))
            C.circle(ctx, *cam.p2((e[0], e[1], -0.03)), max(2, 0.05 * cam.k), C.mixc(metal, s.ink, 0.4))

    lc = C.mixc(_tone('metal'), s.ink, 0.15)
    ym = yb * 0.6       # the column in two: its top under the seat (the seat covers it) and its foot (it can hide feet)

    def lift(ctx):
        cylinder(ctx, cam, cf, 0.0, -0.08, 0.045, -0.08 - yb, lc)

    def lift_low(ctx):
        cylinder(ctx, cam, cf, 0.0, -0.08, 0.045, -0.08 - ym, lc, top_col=lc)
    parts.append(('chair-lift', lift, [O.box(cf - 0.045, cf + 0.045, -0.045, 0.045, yb, ym)]))
    parts.append(('chair-foot', lift_low, [O.box(cf - 0.045, cf + 0.045, -0.045, 0.045, ym, -0.08)]))
    vols = []
    for i in range(5):
        a = math.radians(Ch.get('spin', BASE_SPIN) + 72 * i)
        e = (cf + rr * math.cos(a), rr * math.sin(a), -0.05)
        o = (cf, 0.0, -0.11)
        along = (e[0] - cf, e[1], 0.0)
        ln = math.hypot(along[0], along[1]) or 1.0
        acr = (-along[1] / ln * 0.06, along[0] / ln * 0.06, 0.0)
        vols.append(O.Box((o[0] - acr[0] / 2, o[1] - acr[1] / 2, o[2]), along, acr, (0.0, 0.0, 0.09)))
    parts.append(('chair-base', base, vols))
    seat_box = O.box(f0, f1, -hw, hw, yt, yb)
    # the seat's top hides nothing (it is under what rests on it); its sides can hide what hangs behind them
    top_pts = seat_box.points(cam.V, 3, keep=lambda n: n[2] < -0.9)
    side_pts = seat_box.points(cam.V, 3, keep=lambda n: n[2] > -0.9)
    # the seat's top hides what is under it (the column, the shins hanging behind its front); the thighs that lie on
    # it are drawn again after it (piece 'thighs')
    parts.append(('seat', lambda ctx: box(ctx, cam, f0, f1, -hw, hw, yt, yb, cush, faces=('top',)), ([seat_box], top_pts)))
    parts.append(('seat-sides', lambda ctx: box(ctx, cam, f0, f1, -hw, hw, yt, yb, cush,
                                                faces=('front', 'back', 'left', 'right')), ([seat_box], side_pts)))
    # the backrest and its post: one centred upright under the backrest's middle, from the seat's top up into the
    # backrest, inside the seat's outline (owner, 11 Dec: "The chair back connector to the chair seat is not
    # horizontally centered, and it is passing the limits of the seat")
    b0, b1, bh = Ch['back_f0'], Ch['back_f1'], Ch['back_half']
    pw = Ch['post']
    pc = (b0 + b1) / 2
    pf0, pf1 = pc - pw / 2, pc + pw / 2
    py0 = Ch['back_bot'] - (Ch['back_bot'] - Ch['back_top']) * 0.3
    parts.append(('chair-post', lambda ctx: box(ctx, cam, pf0, pf1, -pw * 0.9, pw * 0.9, py0, yt, metal),
                  [O.box(pf0, pf1, -pw * 0.9, pw * 0.9, py0, yt)]))
    parts.append(('chair-back', lambda ctx: box(ctx, cam, b0, b1, -bh, bh, Ch['back_top'], Ch['back_bot'], col),
                  [O.box(b0, b1, -bh, bh, Ch['back_top'], Ch['back_bot'])]))
    return parts


def _keyboard(ctx, cam, K, top, col):
    s = look.S()
    f0, f1, s0, s1 = K['f'] - K['d'] / 2, K['f'] + K['d'] / 2, -K['w'] / 2, K['w'] / 2
    out = box(ctx, cam, f0, f1, s0, s1, top - K['t'], top, col)
    if 'top' in out:     # rows of keys on the top face, in the same map
        with on_face(ctx, cam, (f1, s0, top - K['t']), (f1, s1, top - K['t']), (f0, s0, top - K['t']), 100, 30) as c:
            for r in range(4):
                for i in range(14 if r < 3 else 3):
                    w_ = 5.6 if r < 3 else (40 if i == 1 else 12)
                    x_ = 3 + i * 6.8 if r < 3 else (3 + [0, 22, 66][i])
                    C.rect(c, x_, 3 + r * 6.6, w_, 5, C.mixc(col, s.ink, 0.22), 1.2)


def _monitor_parts(cam, L, col, screen, t, on):
    """the monitor as pieces: its stand (a foot plate and a neck) and its panel with the screen"""
    M, D = L['monitor'], L['desk']
    s = look.S()
    body = col
    f0, f1 = M['f'], M['f'] + M['t']
    s0, s1 = -M['w'] / 2, M['w'] / 2
    y0, y1 = M['cy'] - M['h'] / 2, M['cy'] + M['h'] / 2
    foot_f = f1 + M['w'] * 0.11
    neck_f = f1 + M['w'] * 0.02
    res = {}
    rot, pv = M.get('rot', 0.0), (f0 + M['t'] / 2, 0.0)
    T = lambda q: turn_about(q, rot, pv)
    foot = (foot_f - M['w'] * 0.16, foot_f + M['w'] * 0.1, -M['w'] * 0.17, M['w'] * 0.17, D['top'] - M['w'] * 0.018, D['top'])
    neck = (neck_f, neck_f + M['w'] * 0.04, -M['w'] * 0.05, M['w'] * 0.05, M['cy'], D['top'] - M['w'] * 0.018)

    def stand(ctx):
        # a plate foot with a thickness, on the desk top, and a neck rising behind the screen into its back
        box(ctx, cam, *foot, C.mixc(body, s.ink, 0.1), rot=rot, pivot=pv)
        box(ctx, cam, *neck, C.mixc(body, s.ink, 0.18), rot=rot, pivot=pv)

    def panel(ctx):
        out = box(ctx, cam, f0, f1, s0, s1, y0, y1, body, rot=rot, pivot=pv)
        if 'front' in out:
            bz = M['bezel']
            sw, sh = M['w'] - 2 * bz, M['h'] - 2 * bz
            tl, tr, bl = T((f0 - 1e-3, s0 + bz, y0 + bz)), T((f0 - 1e-3, s1 - bz, y0 + bz)), T((f0 - 1e-3, s0 + bz, y1 - bz))
            res['screen'] = [cam.p2(tl), cam.p2(tr), cam.p2(T((f0, s1 - bz, y1 - bz))), cam.p2(bl)]
            with on_face(ctx, cam, tl, tr, bl, 1000, 1000 * sh / sw) as c:
                glow = C.mixc(_tone('screen'), _tone('glow'), 0.22 * on)
                C.rect(c, 0, 0, 1000, 1000 * sh / sw, glow)
                if screen:
                    screen(c, 1000, 1000 * sh / sw)
        res['monitor_box'] = out
    return [('stand', stand, [O.box(*foot, rot=rot, pivot=pv), O.box(*neck, rot=rot, pivot=pv)]),
            ('monitor', panel, [O.box(f0, f1, s0, s1, y0, y1, rot=rot, pivot=pv)])], res


def _laptop_parts(cam, L, col, screen, on):
    """the laptop as pieces: its base with the keys, and its lid with the screen"""
    P, Ld, D = L['laptop'], L['lid'], L['desk']
    s = look.S()
    f0, f1 = P['f'] - P['d'] / 2, P['f'] + P['d'] / 2
    s0, s1 = -P['w'] / 2, P['w'] / 2
    y0, y1 = D['top'] - P['t'], D['top']
    res = {}

    def base(ctx):
        out = box(ctx, cam, f0, f1, s0, s1, y0, y1, col)
        if 'top' in out:
            with on_face(ctx, cam, (f1, s0, y0), (f1, s1, y0), (f0, s0, y0), 100, 70) as c:
                C.rect(c, 6, 8, 88, 34, C.mixc(col, s.ink, 0.18), 2)
                C.rect(c, 36, 48, 28, 16, C.mixc(col, s.ink, 0.08), 2)

    a = math.radians(Ld['open'])
    # the lid hinges at the far edge of the base; open past upright it leans back, away from the person
    b = a - math.pi / 2                                   # how far the lid leans back from upright
    e = (math.sin(b), 0.0, -math.cos(b))                  # up the lid, from the hinge to its top edge
    hx = (f1, y0)
    tip = (f1 + Ld['h'] * e[0], y0 + Ld['h'] * e[2])
    lt = P['t'] * 0.55
    n_in = (-math.cos(b), 0.0, -math.sin(b))

    def lid(ctx):
        # the lid as a thin slab between the hinge and its top edge; its inner face (the screen) faces the person
        A0, A1 = (hx[0], s0, hx[1]), (tip[0], s0, tip[1])
        B0, B1 = (hx[0], s1, hx[1]), (tip[0], s1, tip[1])
        out = lambda p: (p[0] - n_in[0] * lt, p[1], p[2] - n_in[2] * lt)
        inner = [A0, B0, B1, A1]
        outer = [out(p) for p in inner]
        faces = [(n_in, inner), ((-n_in[0], 0, -n_in[2]), outer[::-1]),
                 ((0, -1, 0), [A0, A1, out(A1), out(A0)]), ((0, 1, 0), [B0, out(B0), out(B1), B1]),
                 (e, [A1, B1, out(B1), out(A1)])]
        for n, pts in faces:
            if cam.faces(n) > 1e-4:
                pp = [cam.p2(p) for p in pts]
                look.block(ctx, lambda pp=pp: _poly(ctx, pp), _lit(col, n, cam), shadow=False)
        if cam.faces(n_in) > 1e-4:
            m = 0.05
            u = lambda k1, k2: tuple(A0[i] + (B0[i] - A0[i]) * k1 + (A1[i] - A0[i]) * k2 for i in range(3))
            tl, tr, bl = u(m, 1 - m), u(1 - m, 1 - m), u(m, 0.12)
            w_, h_ = 1000, 1000 * (Ld['h'] * 0.83) / (P['w'] * 0.9)
            res['screen'] = [cam.p2(tl), cam.p2(tr), cam.p2(u(1 - m, 0.12)), cam.p2(bl)]
            with on_face(ctx, cam, tl, tr, bl, w_, h_) as c:
                C.rect(c, 0, 0, w_, h_, C.mixc(_tone('screen'), _tone('glow'), 0.22 * on))
                if screen:
                    screen(c, w_, h_)
    lid_vol = O.Box((hx[0], s0, hx[1]), (0.0, s1 - s0, 0.0), (tip[0] - hx[0], 0.0, tip[1] - hx[1]),
                    (-n_in[0] * lt, 0.0, -n_in[2] * lt))
    return [('laptop', base, [O.box(f0, f1, s0, s1, y0, y1)]), ('lid', lid, [lid_vol])], res


# ------------------------------------------------------------------------------------------------- held and placed things
def thing(ctx, cam, kind, f, s_, y, hand, col=None, handle_az=None, t=0.0):
    """a mug, a can, a bottle or a phone standing upright on (f, s_, y), sized by the hand length `hand` (head units).
    handle_az: the mug handle's direction (radians in the f-s plane; default: to the person's right).
    Returns {'box': outline box on screen, 'r': radius, 'h': height, 'axis': (f, s_, y)}."""
    s = look.S()
    hh, dd = BY_HAND[kind]
    h, r = hh * hand, dd * hand / 2
    if kind == 'mug':
        c = s.col(col or 'paper')
        az = math.pi / 2 if handle_az is None else handle_az
        hps = HD.handle_points(np.array((f, s_, y)), HD.UP, r, h, np.array((math.cos(az), math.sin(az), 0.0)), 16)
        hp = lambda u: tuple(hps[int(round(u / math.pi * 16))])
        hd = cam.faces((math.cos(az), math.sin(az), 0))
        handle = lambda: C.line(ctx, [cam.p2(q) for q in hps], C.mixc(c, s.ink, 0.12), max(2, 2 * HD.HANDLE[4] * r * cam.k))
        if hd < 0:
            handle()
        bx, top = cylinder(ctx, cam, f, s_, y, r, h, c)
        if cam.sp > 0.02:     # the coffee inside, under the rim
            _ellipse(ctx, top[0], top[1] + top[3] * 0.15, top[2] * 0.84, top[3] * 0.7); C.fill(ctx, C.mixc(_tone('wood'), s.ink, 0.55))
        if hd >= 0:
            handle()
        return {'box': bx, 'r': r, 'h': h, 'axis': (f, s_, y), 'handle': hp(math.pi / 2)}
    if kind in ('can', 'bottle'):
        c = (s.col(col) if col else (_tone('alarm') if kind == 'can' else s.col('secondary')))
        if kind == 'can':
            bx, top = cylinder(ctx, cam, f, s_, y, r, h, c, top_col=_tone('metal'))
            for v in (0.06, 0.94):
                p = cam.p2((f, s_, y - h * v))
                C.line(ctx, [(p[0] - r * cam.k, p[1]), (p[0] + r * cam.k, p[1])], C.alpha(_tone('metal'), 0.9), max(1.5, 0.06 * r * cam.k))
        else:
            bx, _ = cylinder(ctx, cam, f, s_, y, r, h * 0.66, C.alpha(c, 1.0))
            cylinder(ctx, cam, f, s_, y - h * 0.66, r, h * 0.16, c, taper=0.42)
            bx2, _ = cylinder(ctx, cam, f, s_, y - h * 0.82, r * 0.42, h * 0.18, C.mixc(c, s.ink, 0.1))
            cylinder(ctx, cam, f, s_, y - h * 0.93, r * 0.46, h * 0.07, look.S().col('primary'))
            bx = (bx[0], bx2[1], bx[2], bx[1] + bx[3] - bx2[1])
        return {'box': bx, 'r': r, 'h': h, 'axis': (f, s_, y)}
    if kind == 'phone':      # lying flat on its back, screen up, long side along f
        c = C.mixc(s.ink, s.muted, 0.2) if col is None else s.col(col)
        L_, W_ = BY_HAND['phone'][0] * hand, BY_HAND['phone'][1] * hand
        T = W_ * 0.1
        out = box(ctx, cam, f - L_ / 2, f + L_ / 2, s_ - W_ / 2, s_ + W_ / 2, y - T, y, c)
        if 'top' in out:
            with on_face(ctx, cam, (f + L_ * 0.45, s_ - W_ * 0.42, y - T), (f + L_ * 0.45, s_ + W_ * 0.42, y - T),
                         (f - L_ * 0.45, s_ - W_ * 0.42, y - T), 50, 100) as c2:
                C.rect(c2, 0, 0, 50, 100, C.mixc(_tone('screen'), s.ink, 0.35))
        pts = [p for q in out.values() for p in q]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return {'box': (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)), 'r': W_ / 2, 'h': T, 'axis': (f, s_, y)}
    raise ValueError(kind)


def _ring(cam, c, r, y, a0, a1, n=18):
    """points round a vertical axis c (f, s) at radius r and height y, from angle a0 to a1 (radians in f-s)"""
    return [((c[0] + r * math.cos(a0 + (a1 - a0) * i / n), c[1] + r * math.sin(a0 + (a1 - a0) * i / n), y),
             (math.cos(a0 + (a1 - a0) * i / n), math.sin(a0 + (a1 - a0) * i / n), 0.0)) for i in range(n + 1)]


# the chair's five-star base: one spoke straight forward, between the feet, the next two 72 degrees out past them;
# a spoke at 18 degrees ran under a shoe (owner, 11 Dec: "The chair foot is in front of the shoe. It's kind of weird")
BASE_SPIN = 0.0
# what each grip must touch (motionkit.hands.problems): the palm against the thing, how many fingers or which, the
# thumb, and how far the hand may tilt off level (an upright mug or can is held with the hand level)
GRIP_NEED = {
    ('mug', 'body'): dict(palm=True, touch=3, thumb=True, level=25),
    ('mug', 'handle'): dict(palm=False, touch=('index', 'middle'), thumb=True, level=25),
    ('can', None): dict(palm=True, touch=3, thumb=True, level=25),
    ('bottle', None): dict(palm=True, touch=3, thumb=True, level=25),
    ('phone', None): dict(palm=True, touch=3, thumb=True),
    ('pen', None): dict(palm=False, touch=('index',), thumb=True),
}


def body_vols(rig):
    """the person as volumes for the layer order (motionkit.occlude), in head units: legs (thighs, shins, shoes),
    torso (elliptic slabs from the build's own profile, leaning with the spine), head, upper arms, forearms with hands"""
    st, J = rig.st, rig.J
    B = st['build']
    up = lambda p, d: (p[0], p[1], p[2] - d)
    legs = []
    for nm in 'RL':
        legs += [O.Capsule(J['hip' + nm], J['knee' + nm], B['wThigh'] * 0.5),
                 O.Capsule(J['knee' + nm], J['ankle' + nm], B['wKnee'] * 0.5),
                 O.Capsule(up(J['heel' + nm], B['shoeH'] * 0.45), up(J['toe' + nm], B['shoeH'] * 0.45), B['shoeH'] * 0.45)]
    hipY = rig.hipC[2]
    shY = hipY - B['torso']
    rows = []
    for (u_, W_, D_, F_) in st['torso']:
        y_ = shY + (hipY - shY) * u_
        c = F.lean_rot((F_, 0.0, y_), rig.hipC, rig.lean)
        rows.append((c[2], c[0], D_, W_))
    rows.sort()
    torso = []
    for (y0, f0, d0, w0), (y1, f1, d1, w1) in zip(rows, rows[1:]):
        torso.append(O.Slab(((f0 + f1) / 2, 0.0), (d0 + d1) / 2, (w0 + w1) / 2, y0, y1))
    y0, f0, d0, w0 = rows[-1]
    cap = st.get('seat', .55) * min(w0, d0)
    torso.append(O.Slab((f0, 0.0), d0 * 0.8, w0 * 0.8, y0, y0 + cap))
    head = [O.Capsule(J['headC'], J['headC'], B['headRy'])]
    upper = [O.Capsule(J['sh' + nm], J['elbow' + nm], B['wUpper'] * 0.5) for nm in 'RL']
    fore = []
    for nm in 'RL':
        fore += [O.Capsule(J['elbow' + nm], J['wrist' + nm], B['wElbow'] * 0.5),
                 O.Capsule(J['wrist' + nm], J['hand' + nm], B['wWrist'] * 0.6)]
    return dict(legs=legs, torso=torso, head=head, upper=upper, fore=fore)


def held_arm(kind, how=None, standing=False):
    """the arm that holds a thing at the chest and the hand shape 'held': the hand is then a 3D hand (motionkit.hands)
    drawn with the thing. The forearm rises gently, so the hand can lie level round an upright mug or can and stay
    inside a wrist's range (owner, 13 Dec: "His hand looks pointing for top and diagonal, and his fingers are
    totally horizontal")"""
    if kind == 'phone':
        return (dict(flex=34, abd=10, elbow=112, twist=10) if standing else dict(flex=26, abd=8, elbow=104, twist=22)), 'held'
    if kind == 'pen':
        return (dict(flex=30, abd=12, elbow=84, twist=-6) if standing else dict(flex=30, abd=12, elbow=80, twist=-6)), 'held'
    arm = dict(flex=30, abd=14, elbow=80, twist=-10) if standing else dict(flex=32, abd=14, elbow=80, twist=-10)
    return arm, 'held'


def held_vols(rig, kind, how=None, nm='R'):
    """where a held thing is (as hold() places it), as volumes"""
    g = held_place(rig, kind, how, nm)
    if kind == 'phone':
        c, ax, vy, nrm, w, h, T = g['c'], g['ax'], g['vy'], g['nrm'], g['w'], g['h'], g['T']
        o = tuple(c[i] - ax[i] * w / 2 - vy[i] * h / 2 for i in range(3))
        return [O.Box(o, tuple(ax[i] * w for i in range(3)), tuple(vy[i] * h for i in range(3)),
                      tuple(-nrm[i] * T for i in range(3)))]
    if kind == 'pen':
        a, b = g['obj'].a, g['obj'].b
        return [O.Capsule(tuple(a), tuple(b), g['obj'].r)]
    cx, cs, yb, r, h = g['cx'], g['cs'], g['yb'], g['r'], g['h']
    return [O.box(cx - r, cx + r, cs - r, cs + r, yb - h, yb)]


ROUND = ('mug', 'can', 'bottle')


# the 3D hand that holds a thing is as big on screen as the figure's own mitten on the other arm (owner, 14 Dec:
# "His right hand is smaller than his left hand"): a closing hand with real proportions covers about 0.6 of the
# mitten's area, so the held hand and what it holds are drawn 1.3 times the build's hand length
HAND_3D = 1.3


def held_len(st):
    """the length of the 3D hand that holds a thing: the build's hand, scaled to match the mitten (HAND_3D)"""
    return st['build']['hand'] * HAND_3D


def size_hand(st, kind):
    """the hand length a thing is sized by: the held hand's length (held_len), and a mug, a can or a bottle grows
    with a wide hand (a wide mitt round a small mug leaves no room in the handle for its fingers)"""
    L = held_len(st)
    return L * max(1.0, st.get('skin_set', {}).get('handW', 1.0)) if kind in ROUND else L


def held_place(rig, kind, how=None, nm='R'):
    """The grip of a thing held in hand nm, solved once per rig (motionkit.hands): the hand goes on from the forearm,
    the thing is put against its palm, then every finger closes joint by joint until it touches the thing. Returns
    the hand ('hand'), the thing's shape ('obj') and, for drawing: for a phone its centre c, axes (across ax, along
    vy, the screen's normal nrm toward the eyes), size w x h and thickness T; for a mug, a can or a bottle its axis
    (cx, cs), its bottom yb, radius r, height h and the handle's direction az. The thing is on the INSIDE of the
    palm."""
    cache = rig.__dict__.setdefault('_held', {})
    key = (kind, how, nm, tuple(rig.J['wrist' + nm]), tuple(rig.J['elbow' + nm]))
    if key in cache:
        return cache[key]
    st = rig.st
    L = held_len(st)
    w = st.get('skin_set', {}).get('handW', 1.0)
    J = rig.J
    W, E = np.array(J['wrist' + nm]), np.array(J['elbow' + nm])
    fd = HD._n(W - E)
    side = 1 if nm == 'R' else -1
    g = dict(side=side, nm=nm, fd=fd, kind=kind, how=how, by_handle=False)
    if kind == 'phone':
        ph_h, ph_w = BY_HAND['phone'][0] * L, BY_HAND['phone'][1] * L
        T = ph_w * 0.1
        c0 = W + fd * L * 0.4
        to = np.array(J['headC']) - c0
        hd, box = HD.phone_grip(W, fd, side, L, w, (ph_h, ph_w, T), to)
        g.update(hand=hd, obj=box, c=tuple(box.c), ax=tuple(box.ax[0]), vy=tuple(box.ax[1]), nrm=tuple(box.ax[2]),
                 w=ph_w, h=ph_h, T=T)
    elif kind == 'pen':
        hd, pen = HD.pen_grip(W, fd, side, L, w, BY_HAND['pen'][0] * L, BY_HAND['pen'][1] * L / 2)
        g.update(hand=hd, obj=pen)
    else:
        hh, dd = BY_HAND[kind]
        h, r = hh * size_hand(st, kind), dd * size_hand(st, kind) / 2
        if kind == 'mug' and how == 'handle':
            hd, obj, base, out = HD.handle_grip(W, fd, side, L, w, r, h)
            g['by_handle'] = True
        else:
            hd, cyl = HD.wrap(W, fd, side, L, w, r, h)
            base = cyl.base
            out = None
            obj = cyl
            if kind == 'mug':
                # the handle turned away from the palm and the fingers, toward the wrist's side of the far half
                out = HD._level(hd.n * 0.55 - hd.d * 0.85)
                obj = HD.mug_shape(base, HD.UP, r, h, out)
            HD.finish_wrap(hd, obj, body=cyl)
        g.update(hand=hd, obj=obj, cx=float(base[0]), cs=float(base[1]), yb=float(base[2]), r=r, h=h,
                 az=(math.atan2(out[1], out[0]) if out is not None else None))
    g['P'] = tuple(HD.palm_point(g['hand']))
    cache[key] = g
    return g


def aim_hand(rig, kind, how=None, nm='R'):
    """Point the rig's hand the way its grip holds it, so the sleeve's cuff and the volumes follow the 3D hand: the
    hand's direction for the arm key 'hand_dir', also set on the rig now. Returns the direction."""
    g = held_place(rig, kind, how, nm)
    d = tuple(float(v) for v in g['hand'].d)
    W = rig.J['wrist' + nm]
    rig.J['hand' + nm] = tuple(W[i] + d[i] * rig.st['build']['hand'] * .55 for i in range(3))
    return d


def held_behind(rig, nm='R'):
    """True when the lens sees the held thing behind the body (a phone at the face seen from behind): draw it with
    hold(..., fingers=False) BEFORE the person, so the head and the body cover it."""
    J = rig.J
    P = J['hand' + nm]
    pd = rig.proj(P)[2]
    body = rig.proj((0.0, 0.0, J['shR'][2]))[2]
    return pd < body - 0.15 and abs(rig.proj(P)[0] - rig.proj(J['headC'])[0]) < rig.k * 1.2


def hold(ctx, rig, kind, nm='R', col=None, how=None, t=0.0, pitch=None, fingers=True):
    """Draw a thing held in hand 'R' or 'L' (see _hold); while motionkit.sense looks, note it and its problems"""
    out = _hold(ctx, rig, kind, nm, col, how, t, pitch, fingers)
    if C.FOCUS is not None:
        x, y, w, h = out['box']
        C.focus(ctx, x + w / 2, y + h / 2, max(w, h) * 1.1, f'held {kind}')
        if fingers:
            PROBLEMS.extend(f'held {kind}: {p}' for p in grip_problems(rig, out, (kind, how)))
    return out


def _sleeve(rig, nm):
    """the forearm's end with its cuff, as a shape that covers the base of the hand where it is in front of it"""
    B = rig.st['build']
    J = rig.J
    E, W, H = np.array(J['elbow' + nm]), np.array(J['wrist' + nm]), np.array(J['hand' + nm])
    cuff = W + (H - W) * 0.3
    return HD.Capsule(E + (W - E) * 0.5, cuff, B['wWrist'] * 0.56)


def body_shapes(rig, thin=0.92):
    """the drawn person as shapes for motionkit.hands.cover, each a little thinner than drawn (thin): both arms as
    tapered bars (a sleeve runs on to its cuff over the base of the hand, a bare arm stops at the wrist), the head
    and the torso's slabs. What is in front of a held thing or its hand covers it there."""
    st, J = rig.st, rig.J
    B = st['build']
    o = F.outfit_of(st)
    bk = F.BULK.get(o, 1.0)
    out = []
    for nm in 'RL':
        S_, E, W, H = (np.array(J[k + nm]) for k in ('sh', 'elbow', 'wrist', 'hand'))
        out.append(HD.Cone(S_, E, B['wUpper'] * 0.5 * thin, B['wElbow'] * 0.5 * thin))
        if o in ('tee', 'tank'):
            out.append(HD.Cone(E, W, B['wElbow'] * 0.5 * thin, B['wWrist'] * 0.5 * thin, flat_b=True))
        else:
            out.append(HD.Cone(E, W + (H - W) * 0.3, B['wElbow'] * 0.5 * bk * thin, B['wWrist'] * 0.59 * 0.98, flat_b=True))
    out.append(HD.Capsule(J['headC'], J['headC'], min(B['headRx'], B['headRy']) * thin))
    for v in body_vols(rig)['torso']:
        out.append(HD.Slab(v.cf, v.cs, v.a * thin, v.b * thin, v.y0, v.y1))
    return out


def _hold(ctx, rig, kind, nm='R', col=None, how=None, t=0.0, pitch=None, fingers=True):
    """Draw a thing held in hand 'R' or 'L' of a person (drawn before it, or after it when fingers=False: the thing
    is behind the body): the thing, then ONE 3D hand round it (motionkit.hands), the palm against it and every
    finger closed on it from the knuckle line, traced with the thing and the sleeve so each covers the other only
    where it is in front. kind: 'mug' (how='body' or 'handle'), 'can', 'bottle', 'phone', 'pen'.
    Returns {'box': the thing's outline on screen, 'palm': palm point, 'hand': the hand, 'obj': the thing's shape}."""
    g = held_place(rig, kind, how, nm)
    st = rig.st
    yaw = rig.p['yaw']
    ph = rig.p.get('pitch', 0.0) if pitch is None else pitch
    cam = Cam(rig.p['x'], rig.p['y'], rig.k, yaw, ph)
    res = {}
    HD.cover(ctx, cam, lambda c_: res.update(_hold_draw(c_, rig, kind, nm, col, how, t, pitch)),
             [g['obj'], HD.HandShape(g['hand'])], body_shapes(rig), 0.1 * st['build']['hand'])
    return res


def _hold_draw(ctx, rig, kind, nm, col, how, t, pitch):
    """the held thing and its hand, drawn in that order (_hold lets the body show through where it is in front)"""
    st = rig.st
    B = st['build']
    hand = B['hand']
    yaw = rig.p['yaw']
    ph = rig.p.get('pitch', 0.0) if pitch is None else pitch
    root = (rig.p['x'], rig.p['y'])
    cam = Cam(root[0], root[1], rig.k, yaw, ph)
    g = held_place(rig, kind, how, nm)
    hd, obj = g['hand'], g['obj']
    s = look.S()
    skin = rig.hands[nm][3] if nm in getattr(rig, 'hands', {}) else F.hexc(st['palette']['skin'])
    skin = rig.inked(skin) if getattr(rig, 'inked', None) else skin
    line, line_px = getattr(rig, 'line', None) or (None, None)
    out = dict(kind=kind, nm=nm, side=g['side'], hand=hd, obj=obj, fd=g['fd'], by_handle=g['by_handle'],
               palm3=g['P'], palm=cam.p2(g['P']))
    occ = [obj]
    if kind == 'phone':
        c, nrm, ax, vy, ph_w, ph_h, T = (np.array(g['c']), np.array(g['nrm']), np.array(g['ax']), np.array(g['vy']),
                                        g['w'], g['h'], g['T'])
        corner = lambda a, b, d=0.0: tuple(c + ax * a * ph_w / 2 + vy * b * ph_h / 2 + nrm * (T / 2 - d))
        front = [corner(-1, 1), corner(1, 1), corner(1, -1), corner(-1, -1)]
        back = [corner(-1, 1, T), corner(1, 1, T), corner(1, -1, T), corner(-1, -1, T)]
        body = C.mixc(s.ink, s.muted, 0.2) if col is None else s.col(col)
        nrm_t = tuple(nrm)
        faces = [(nrm_t, front), (tuple(-v for v in nrm), back[::-1])]
        for i in range(4):
            j = (i + 1) % 4
            e = tuple((front[i][k] + front[j][k]) / 2 - c[k] for k in range(3))
            faces.append((e, [front[i], front[j], back[j], back[i]]))
        for nn, pts in faces:
            if cam.faces(nn) > 1e-4:
                pp = [cam.p2(p) for p in pts]
                look.block(ctx, lambda pp=pp: _poly(ctx, pp), _lit(body, nn, cam), shadow=False)
        screen_seen_ = cam.faces(nrm_t) > 1e-4
        if screen_seen_:
            with on_face(ctx, cam, corner(-0.86, 0.9), corner(0.86, 0.9), corner(-0.86, -0.9), 50, 100) as c2:
                C.rect(c2, 0, 0, 50, 100, C.mixc(_tone('screen'), _tone('glow'), 0.3))
        HD.render(ctx, cam, hd, occluders=occ, col=skin, ink=line, ink_w=line_px)
        pts2 = [cam.p2(p) for p in front + back]
        xs, ys = [p[0] for p in pts2], [p[1] for p in pts2]
        out.update(box=(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)), screen_normal=nrm_t,
                   screen_seen=screen_seen_, c3=tuple(c))
        return out
    if kind == 'pen':
        pcol = s.col(col) if col else s.col('primary')
        # the barrel, and its point: a thinner, darker end, so the pen has a writing end wherever it lies
        ax = HD._n(obj.a - obj.b)
        neck = obj.a - ax * obj.r * 3.6
        HD.draw_thing(ctx, cam, HD.Capsule(obj.a - ax * obj.r * 0.6, neck, obj.r * 0.5), C.shade(pcol, -0.4), occluders=[], size=hand)
        HD.draw_thing(ctx, cam, HD.Capsule(neck, obj.b, obj.r), pcol, occluders=[], size=hand)
        HD.render(ctx, cam, hd, occluders=occ, col=skin, ink=line, ink_w=line_px)
        a_, b_ = cam.p2(obj.a), cam.p2(obj.b)
        out.update(box=(min(a_[0], b_[0]), min(a_[1], b_[1]), abs(a_[0] - b_[0]) + 1, abs(a_[1] - b_[1]) + 1))
        return out
    info = thing(ctx, cam, kind, g['cx'], g['cs'], g['yb'], size_hand(st, kind), col=col, handle_az=g['az'], t=t)
    HD.render(ctx, cam, hd, occluders=occ, col=skin, ink=line, ink_w=line_px)
    out.update(box=info['box'], axis=(g['cx'], g['cs'], g['yb']), r=g['r'], h=g['h'], mug_axis=(g['cx'], g['cs']),
               handle3=info.get('handle'))
    return out


# ------------------------------------------------------------------------------------------------- the whole set
class Result:
    """what draw() returns: rig, screen corners, head box, draw order, problems"""

    def __init__(self):
        self.rig = None
        self.screen = None
        self.head = None
        self.parts = []
        self.order = []
        self.L = None
        self.cam = None
        self.problems = []
        self.depth = {}
        self.need, self.fixed, self.broken, self.pieces = [], [], [], []

    def report(self):
        """the physical-sense problems of this desk shot (empty when sound)"""
        return list(self.problems)


def _rig_box(rig, names):
    pts = [rig.proj(rig.J[n])[:2] for n in names if n in rig.J]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


BODY = ('legs', 'thighs', 'hair', 'torso', 'torso-up', 'head', 'upperR', 'upperL', 'foreR', 'foreL')     # draw()'s parts of the person


def draw(ctx, x, y, height, build='pop', view='three-quarter', yaw=None, pitch=None, device='monitor', items=('mug',),
         holding=None, expr='thinking', screen=None, t=None, seed=0, on=1.0, desk_col=None, chair_col='primary',
         device_col=None, head_turn=0.0, pose='sit-type', palette=None, cheat=None):
    """Draw a person seated at a desk with a computer, everything in one camera. x, y: the person's ground point
    (between where the feet would be standing; the chair is behind it, the desk in front of it); height: standing
    height in px. view: a name from VIEWS, or give yaw (90 faces the lens) and pitch (degrees down).
    device: 'monitor' (with a keyboard) or 'laptop'. items: things on the desk ('mug', 'phone', 'can', 'bottle').
    holding: None, or (kind, how) to hold a thing in the right hand instead of typing with it ('mug', 'body'),
    ('mug', 'handle'), ('can', None), ('phone', None). screen: fn(ctx, w, h) draws the film's picture on the
    screen in a flat w x h box. Returns a Result: rig, screen corners, head box, the draw order and its problems."""
    st = _st(build)
    vy, vp = VIEWS.get(view, (48, 14))
    yaw = vy if yaw is None else yaw
    pitch = vp if pitch is None else pitch
    cheat = VIEW_CHEAT.get(view, 0.0) if cheat is None else cheat
    L = layout(st, device, pose, items, cheat)
    k = height / F.stature(st)
    cam = Cam(x, y, k, yaw, pitch)
    s = look.S()
    wood = _tone('wood') if desk_col is None else s.col(desk_col)
    dcol = C.mixc(s.ink, s.muted, 0.25) if device_col is None else s.col(device_col)
    R = Result()
    R.L, R.cam = L, cam
    exprs = expr if expr in F.EXPR else 'neutral'
    joints = {}
    if holding is not None:
        kind = holding[0]
        joints['armR'], joints['handR'] = held_arm(kind, holding[1])
        if kind == 'phone':
            joints['nod'] = 14           # looking down at it
    if head_turn:
        joints['turn'] = head_turn
    pose_d = posed(st, pose, yaw, device)
    for kk, v in joints.items():
        pose_d[kk] = {**pose_d[kk], **v} if isinstance(v, dict) and isinstance(pose_d.get(kk), dict) else v
    pose_d['pitch'] = pitch
    # draw the person off-screen first to get the rig (the layers below draw it again, part by part)
    probe = cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4)
    keep, C.FOCUS = C.FOCUS, None
    rig = F.person(cairo.Context(probe), x, y, height, st, pose_d, yaw=yaw, expr=exprs, t=t, seed=seed, palette=palette)
    rig.torso_outline = None       # the probe drew the torso: the pieces below set it again when they draw it
    rig.arm_quad = None            # likewise the upper arms' shapes, for a forearm folded over one (figure.seamed)
    rig.arm_web = True             # close the sliver of room between a far arm and the body (figure.up_fn)
    C.FOCUS = keep
    R.rig = rig
    if holding is not None:
        pose_d['armR']['hand_dir'] = aim_hand(rig, holding[0], holding[1], 'R')
    face = F.EXPR[exprs]

    front = cam.st >= 0                    # the lens sees the person's front (the desk is between them and us)
    # the person as four pieces: legs, the torso with the upper arms (and the forearms when seen from behind), the
    # head, and the forearms when seen from the front (they lie over the desk top and the keys)
    pieces = []
    bv = body_vols(rig)
    # the person as pieces: legs, torso, head, and each arm's upper arm and forearm with its hand apart, so a far
    # forearm goes under a near upper arm and a forearm on the desk goes over its top
    pieces.append(('legs', lambda ctx: F.draw(ctx, rig, face, only={1}), bv['legs']))
    # the thighs again, over the seat they lie on; the whole legs go first, under the seat that hides the shins
    pieces.append(('thighs', lambda ctx: F.draw(ctx, rig, face, only={1.05}), [v for i, v in enumerate(bv['legs']) if i % 3 == 0]))
    # hanging hair is its own piece, under both upper arms and the torso while the face shows (owner, 11 Dec: "her
    # hair that is behind everything, still appearing on top of the short sleeve"); from behind it stays with the torso
    hair_apart = F.back_hair_turned(rig) < .5
    if hair_apart:
        pieces.append(('hair', lambda ctx: F.draw(ctx, rig, face, only={1.9}), ([], [])))
    pieces.append(('torso', lambda ctx: F.draw(ctx, rig, face, only={2} if hair_apart else {1.9, 2}), bv['torso']))
    pieces.append(('head', lambda ctx: F.draw(ctx, rig, face, only={3}), bv['head']))
    for i, nm in enumerate('RL'):
        pieces.append(('upper' + nm, lambda ctx, nm=nm: F.draw(ctx, rig, face, only={(4, nm)}), [bv['upper'][i]]))
        pieces.append(('fore' + nm, lambda ctx, nm=nm: F.draw(ctx, rig, face, only={(5, nm)}), bv['fore'][2 * i: 2 * i + 2]))
    for name, fn, vols in _chair_parts(cam, L, s.col(chair_col)):
        pieces.append((name, fn, vols))
    for name, fn, vols in _desk_parts(cam, L, wood):
        pieces.append((name, fn, vols))
    res = {}
    D = L['desk']
    on_top = []
    if device == 'monitor':
        K = L['keyboard']
        pieces.append(('keyboard', lambda ctx: _keyboard(ctx, cam, K, D['top'], C.mixc(dcol, s.paper, 0.25)),
                       [O.box(K['f'] - K['d'] / 2, K['f'] + K['d'] / 2, -K['w'] / 2, K['w'] / 2, D['top'] - K['t'], D['top'])]))
        mparts, res = _monitor_parts(cam, L, dcol, screen, t or 0.0, on)
        pieces += mparts
        on_top = ['keyboard', 'stand', 'monitor']      # the screen stands over the top: drawn after it (owner, 11 Dec: "The monitor jumped to be behind the table")
    else:
        lparts, res = _laptop_parts(cam, L, _tone('metal') if device_col is None else dcol, screen, on)
        pieces += lparts
        on_top = ['laptop', 'lid']
    hand_ = st['build']['hand']
    for it, q in L['items'].items():
        if holding is not None and holding[0] == it:
            continue
        hh, dd = BY_HAND[it]
        hand_ = size_hand(st, it)
        if it == 'phone':
            vol = O.box(q['f'] - hh * hand_ / 2, q['f'] + hh * hand_ / 2, q['s'] - dd * hand_ / 2, q['s'] + dd * hand_ / 2,
                        q['y'] - dd * hand_ * 0.1, q['y'])
        else:
            r_ = dd * hand_ / 2
            vol = O.box(q['f'] - r_, q['f'] + r_, q['s'] - r_, q['s'] + r_, q['y'] - hh * hand_, q['y'])
        pieces.append((it, lambda ctx, it=it, q=q, hand_=hand_: thing(ctx, cam, it, q['f'], q['s'], q['y'], hand_, t=t or 0.0), [vol]))
        on_top.append(it)
    hand_piece = 'foreR'
    if holding is not None:
        hk = holding
        pieces.append(('held', lambda ctx: R.parts.append(('held', hold(ctx, rig, hk[0], 'R', how=hk[1], t=t or 0.0))),
                       held_vols(rig, hk[0], hk[1])))
    # what must come after what, whatever the camera: the legs and the torso as the figure sorts them, the head on
    # the torso, the thighs on the seat, what stands on the desk after its top, the hands over the keys they type on,
    # a held thing after the hand that holds it, each forearm after its own upper arm where they meet at the elbow
    leg_d = sum(cam.depth(J_) for J_ in (rig.J['hipR'], rig.J['kneeR'], rig.J['ankleR'], rig.J['hipL'], rig.J['kneeL'], rig.J['ankleL'])) / 6
    torso_d = cam.depth((0.0, 0.0, rig.J['hipR'][2] - st['build']['torso'] * 0.5))
    fixed = [('torso', 'legs') if leg_d > torso_d else ('legs', 'torso'), ('torso', 'head'),
             ('torso', 'thighs') if leg_d > torso_d else ('thighs', 'torso'), ('legs', 'thighs'), ('seat', 'thighs'),
             ('seat', 'torso'), ('seat-sides', 'thighs'),
             ('seat', 'seat-sides'),
             # the post rises from the seat's top into the backrest: under both; the column under the seat
             ('chair-post', 'chair-back'), ('seat', 'chair-post'), ('chair-lift', 'seat'), ('chair-lift', 'seat-sides'), ('chair-base', 'chair-foot'), ('chair-lift', 'chair-foot')]
    fixed += [('desk-top', n) for n in on_top]
    # the legs and the panel hang under the top: the top is drawn over them in every view (owner, 11 Dec: "the
    # vertical poles of the table ... should be behind the tabletop, not in front of it")
    under = [p[0] for p in pieces if p[0].startswith('desk-leg') or p[0] == 'desk-panel']
    fixed += [(n, 'desk-top') for n in under]
    if hair_apart:
        fixed += [('hair', n) for n in ('upperR', 'upperL', 'torso', 'head')]
    for nm in 'RL':
        # the shoulder: an upper arm on the lens's side of the torso lies over it, the far one under it
        sd = cam.depth(rig.J['sh' + nm]) - cam.depth((rig.J['sh' + nm][0], 0.0, rig.J['sh' + nm][2]))
        fixed.append(('torso', 'upper' + nm) if sd >= 0 else ('upper' + nm, 'torso'))
        fixed += [(n, 'fore' + nm) for n in ('keyboard', 'laptop') if any(p[0] == n for p in pieces)]
    if holding is not None:
        fixed.append((hand_piece, 'held'))
    skip = [('legs', 'torso'), ('torso', 'head'), ('seat', 'seat-sides'), (hand_piece, 'held'),
            ('thighs', 'torso'), ('legs', 'thighs'), ('seat', 'thighs'), ('seat', 'torso'), ('seat-sides', 'thighs'),
            ('chair-post', 'chair-back'), ('seat', 'chair-post'), ('seat-sides', 'chair-post'),
            ('chair-lift', 'seat'), ('chair-lift', 'seat-sides'), ('chair-base', 'chair-foot'), ('chair-lift', 'chair-foot'),
            ('upperR', 'torso'), ('upperL', 'torso')]
    skip += [(n, 'fore' + nm) for n in ('keyboard', 'laptop') for nm in 'RL']
    P_ = []
    for n, f_, v in pieces:
        v, pts = v if isinstance(v, tuple) else (v, None)
        dp = [cam.depth(x.c) for x in v] or [cam.depth(p_) for p_ in pts] or [cam.depth(rig.J['headC'])]
        P_.append(O.Piece(n, v, cam.V, sum(dp) / len(dp), pts=pts))
    # the thighs hide the seat's top, but they are drawn again over it: only the seat hiding the shins counts
    no_need = {('seat', 'legs')}
    need = [x for x in O.needs(P_, cam.V, skip=skip) if (x[0], x[1]) not in no_need]
    order, broken = O.solve(P_, need, fixed)
    # a far elbow behind the torso shows as a round bump on the chest even when only a sample point or two say so
    # (owner, 11 Dec: "her elbow is still appearing on top of the torso on the side view"): any torso pair cuts it
    if any(('torso' in (a_, b_) and n_ >= 1) or ('legs' in (a_, b_) and n_ >= 3) for a_, b_, n_ in broken):
        # the torso is both behind the desk's edge (the lap) and in front of a far elbow: cut it at the desk top's
        # height. The whole torso goes first; its upper part is drawn again, clipped, where the upper part belongs
        Dt = L['desk']['top']
        tp = next(p_ for p_ in P_ if p_.name == 'torso')
        lo, hi = [], []
        for v in tp.vols:       # each slab cut at the desk top's height
            if v.y1 <= Dt:
                hi.append(v)
            elif v.y0 >= Dt:
                lo.append(v)
            else:
                hi.append(O.Slab((v.cf, v.cs), v.a, v.b, v.y0, Dt))
                lo.append(O.Slab((v.cf, v.cs), v.a, v.b, Dt, v.y1))
        fr = max(v.cf + v.a for v in hi) if hi else 0.0
        # the cut on screen: a level line at the desk top's height, along whichever body axis the camera sees longer.
        # Across the body (s) seen from the front; along it (f) from the side, where a line across the body was
        # nearly end-on and cut the torso slantwise, letting a far elbow show through it (owner, 11 Dec)
        a2, b2 = cam.p2((fr, -2.0, Dt)), cam.p2((fr, 2.0, Dt))
        a3, b3 = cam.p2((-2.0, 0.0, Dt)), cam.p2((2.0, 0.0, Dt))
        if math.hypot(b3[0] - a3[0], b3[1] - a3[1]) > math.hypot(b2[0] - a2[0], b2[1] - a2[1]):
            a2, b2 = a3, b3

        def upper(ctx):
            ctx.save()
            dx, dy = b2[0] - a2[0], b2[1] - a2[1]
            n_ = math.hypot(dx, dy) or 1.0
            ux, uy = dx / n_ * 1e4, dy / n_ * 1e4
            nx, ny = (dy / n_ * 1e4, -dx / n_ * 1e4) if dx >= 0 else (-dy / n_ * 1e4, dx / n_ * 1e4)
            ctx.new_path()
            ctx.move_to(a2[0] - ux, a2[1] - uy); ctx.line_to(a2[0] + ux, a2[1] + uy)
            ctx.line_to(a2[0] + ux + nx, a2[1] + uy + ny); ctx.line_to(a2[0] - ux + nx, a2[1] - uy + ny)
            ctx.close_path(); ctx.clip()
            F.draw(ctx, rig, face, only={2} if hair_apart else {1.9, 2})
            ctx.restore()
        up_pts = [p_ for v in hi for p_ in v.points(cam.V)]
        tp.vols = lo
        P_.append(O.Piece('torso-up', hi, cam.V, sum(cam.depth(v.c) for v in hi) / max(1, len(hi)), pts=up_pts))
        pieces.append(('torso-up', upper, hi))
        fixed += [('torso', 'torso-up'), ('torso-up', 'head')]
        skip += [('torso', 'torso-up'), ('torso-up', 'head'), ('torso-up', 'upperR'), ('torso-up', 'upperL')]
        for nm in 'RL':
            sd = cam.depth(rig.J['sh' + nm]) - cam.depth((rig.J['sh' + nm][0], 0.0, rig.J['sh' + nm][2]))
            fixed.append(('torso-up', 'upper' + nm) if sd >= 0 else ('upper' + nm, 'torso-up'))
        need = [x for x in O.needs(P_, cam.V, skip=skip) if (x[0], x[1]) not in no_need]
        order, broken = O.solve(P_, need, fixed)
    R.need, R.fixed, R.broken, R.pieces = need, fixed, broken, P_
    fns = {n: f_ for n, f_, v in pieces}
    C.soft_shadow(ctx, x + (L['desk']['near'] + L['desk']['far']) / 2 * cam.ct * k, y + 0.3 * k * cam.sp,
                  D['half'] * k * 1.05, max(4, D['half'] * k * 0.12 + 0.6 * k * cam.sp), 0.18)
    im = None
    if F.mannered(ctx, height):                      # the person by the same hand as the desk, in one drawing
        body = [n for n in order if n in BODY]
        im = F.InManner(ctx, [fns[n] for n in body], at=(x, y))
        rig.inked, rig.line = im.ink, im.line()
    for name in order:
        if im is not None and name in BODY:
            im.part(ctx, fns[name])
        else:
            fns[name](ctx)
        R.order.append(name)
    R.screen = res.get('screen')
    hb = _rig_box(rig, ['headC'])
    hr = st['build']['headRy'] * k
    R.head = (hb[0] - hr, hb[1] - hr * 1.1, 2 * hr, 2.2 * hr)
    R.problems = check(R, device)
    for pr in R.parts:
        if pr[0] == 'held':
            R.problems += grip_problems(rig, pr[1], holding)
    R.problems = [p for p in R.problems if not p.startswith('held')] if C.FOCUS is not None else R.problems
    if C.FOCUS is not None:
        for nm in 'RL':
            C.focus(ctx, *rig.screen('hand' + nm), st['build']['hand'] * k * 1.8, f'desk: hand {nm}')
        if R.screen:
            xs, ys = [p[0] for p in R.screen], [p[1] for p in R.screen]
            C.focus(ctx, sum(xs) / 4, sum(ys) / 4, max(max(xs) - min(xs), max(ys) - min(ys)) * 0.6, 'desk: screen')
        for it, q in L['items'].items():
            if holding is not None and holding[0] == it:
                continue
            C.focus(ctx, *cam.p2((q['f'], q['s'], q['y'])), st['build']['hand'] * k * 1.4, f'desk: {it} on the top')
        PROBLEMS.extend(R.problems)
    return R


PROBLEMS = []        # filled while motionkit.sense looks at a film: every problem a desk shot found


# ------------------------------------------------------------------------------------------------- checks
def _area(poly):
    return abs(sum(poly[i][0] * poly[i - 1][1] - poly[i - 1][0] * poly[i][1] for i in range(len(poly)))) / 2


def face_seen(cam):
    """how much of the face the lens sees, 0 (back of the head) to 1 (front)"""
    return max(0.0, cam.st)


def screen_seen(cam, device='monitor', L=None):
    """how square the screen is to the lens, 0 (edge-on or its back) to 1"""
    if device == 'monitor':
        rot = ((L or {}).get('monitor') or {}).get('rot', 0.0)
        return max(0.0, cam.faces(turn_about((-1.0, 0.0, 0.0), rot, (0.0, 0.0))))
    b = math.radians((L or {}).get('lid', {}).get('open', 108)) - math.pi / 2
    return max(0.0, cam.faces((-math.cos(b), 0.0, -math.sin(b))))


def arm_gaps(R, size=600):
    """slivers of the room seen between an arm and the body, as (area in px, box): the person alone is drawn again
    on a clear surface, and every clear pixel there that no edge of the picture reaches, between the shoulders'
    height and the elbows, and that the whole desk shot leaves clear too, belongs to one (owner, 11 Dec: a light
    spike by the wrist in the orbit shot). R must have been drawn at x=size/2 on a clear size x size surface."""
    import numpy as np
    rig = R.rig
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    F.draw(cairo.Context(s), rig)
    s.flush()
    a = np.ndarray((size, s.get_stride() // 4), np.uint32, s.get_data())[:, :size] >> 24
    empty = a < 8
    reach = np.zeros_like(empty)
    reach[0, :], reach[-1, :], reach[:, 0], reach[:, -1] = empty[0, :], empty[-1, :], empty[:, 0], empty[:, -1]
    while True:
        g = reach.copy()
        g[1:] |= reach[:-1]
        g[:-1] |= reach[1:]
        g[:, 1:] |= reach[:, :-1]
        g[:, :-1] |= reach[:, 1:]
        g &= empty
        if (g == reach).all():
            break
        reach = g
    hole = empty & ~reach
    B = rig.st['build']
    ey = max(rig.screen('elbowR')[1], rig.screen('elbowL')[1]) + B['wElbow'] * rig.k * .6
    sy = max(rig.screen('shR')[1], rig.screen('shL')[1]) + B['upper'] * rig.k * .3
    hole[int(max(0, ey)):] = False
    hole[:int(max(0, sy))] = False
    full = getattr(R, 'surface', None)
    if full is not None:
        full.flush()
        b = np.ndarray((size, full.get_stride() // 4), np.uint32, full.get_data())[:, :size] >> 24
        hole &= b < 8
    n = int(hole.sum())
    if not n:
        return None
    ys, xs = np.nonzero(hole)
    return n, (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))


def _seg_dist(a, b, c, d):
    """the least distance between two segments ab and cd in a plane"""
    def pt(p, q, r):
        dx, dy = r[0] - q[0], r[1] - q[1]
        L2 = dx * dx + dy * dy
        u = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - q[0]) * dx + (p[1] - q[1]) * dy) / L2))
        return math.hypot(p[0] - q[0] - u * dx, p[1] - q[1] - u * dy)

    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    if cross(a, b, c) * cross(a, b, d) < 0 and cross(c, d, a) * cross(c, d, b) < 0:
        return 0.0
    return min(pt(a, c, d), pt(b, c, d), pt(c, a, b), pt(d, a, b))


def _span(bx, i):
    """the extent (low, high) of an occlude box along axis i of the person's frame"""
    v = [bx.o[i] + a * bx.e[0][i] + b * bx.e[1][i] + c * bx.e[2][i] for a in (0, 1) for b in (0, 1) for c in (0, 1)]
    return min(v), max(v)


def check(R, device='monitor'):
    """The physical sense of a desk shot, as problems (empty when sound):
    - the screen faces the person's eyes (its normal within 35 degrees of the line to the eyes) and is at a
      reading distance (0.8 to 1.8 arm's lengths), its middle between the chin and a little over the eyes;
    - the hands reach the keys (the palms within a hand's length of the keyboard or the laptop's keys);
    - the desk top is under the forearms (between the elbow's and the wrist's height, give or take a wrist);
    - the seat is under the hips, the feet reach the floor;
    - nothing on the desk stands off its top or inside another thing;
    - layer order: the desk top before what stands on it, the arms after the keyboard, the screen's stand never
      over the screen."""
    bad = []
    L, rig, cam = R.L, R.rig, R.cam
    J, B = rig.J, rig.st['build']
    D = L['desk']
    eye = L['eye']
    if device == 'monitor':
        M = L['monitor']
        to = (eye[0] - M['f'], eye[1], eye[2] - M['cy'])
        dist = math.sqrt(sum(v * v for v in to))
        n = turn_about((-1.0, 0.0, 0.0), M.get('rot', 0.0), (0.0, 0.0))
        cosang = (n[0] * to[0] + n[1] * to[1]) / dist
        if cosang < math.cos(math.radians(CHEAT_MAX + 2)):
            bad.append(f'screen: turned {math.degrees(math.acos(max(-1, min(1, cosang)))):.0f} degrees away from the eyes ({CHEAT_MAX} at most)')
        if not 0.8 <= dist / L['reach'] <= 1.8:
            bad.append(f'screen: {dist / L["reach"]:.2f} arm lengths from the eyes (0.8 to 1.8)')
        chin = J['headC'][2] + B['headRy']
        if not (eye[2] - B['headRy'] * 0.5 <= M['cy'] <= chin + B['headRy'] * 0.6):
            bad.append('screen: its middle is not between the eyes and the chin')
        if M['cy'] + M['h'] / 2 > D['top']:
            bad.append('screen: its bottom goes into the desk top')
        if not D['near'] < M['f'] < D['far']:
            bad.append('screen: does not stand on the desk')
        kb = L['keyboard']
    else:
        kb = L['laptop']
    for nm in 'RL':
        hd = J['hand' + nm]
        if R.parts and nm == 'R' and any(p[0] == 'held' for p in R.parts):
            continue
        gap = math.hypot(hd[0] - kb['f'], max(0.0, abs(hd[1]) - kb['w'] / 2))
        if gap > kb['d'] / 2 + B['hand'] * 0.6:
            bad.append(f'hand {nm}: {gap:.2f} hu off the keys')
        if abs(hd[2] - (D['top'] - kb['t'])) > B['hand'] * 0.5:
            bad.append(f'hand {nm}: {abs(hd[2] - (D["top"] - kb["t"])):.2f} hu above or under the keys')
    held_R = bool(R.parts) and any(p_[0] == 'held' for p_ in R.parts)
    E, W = (J['elbowL'], J['wristL']) if held_R else (J['elbowR'], J['wristR'])   # the arm still typing
    if not (min(E[2], W[2]) - B['wWrist'] * 1.5 <= D['top'] <= max(E[2], W[2]) + B['wWrist'] * 1.5):
        bad.append('desk: its top is not under the forearms')
    Ch = L['chair']
    if not Ch['f0'] <= J['hipR'][0] <= Ch['f1']:
        bad.append('chair: the hips are off the seat')
    for nm in 'RL':
        if abs(J['heel' + nm][2]) > 0.06:
            bad.append(f'foot {nm}: {J["heel" + nm][2]:.2f} hu off the floor')
    # no spoke of the chair's base runs under a shoe: on the floor, every spoke keeps clear of each shoe's outline
    # (owner, 11 Dec: "The chair foot is in front of the shoe. It's kind of weird")
    cf_ = (Ch['f0'] + Ch['f1']) / 2
    rr_ = (Ch['f1'] - Ch['f0']) * 0.62
    for nm in 'RL':
        h_, t_ = J['heel' + nm], J['toe' + nm]
        for i in range(5):
            a_ = math.radians(Ch.get('spin', BASE_SPIN) + 72 * i)
            e_ = (cf_ + rr_ * math.cos(a_), rr_ * math.sin(a_))
            if _seg_dist((cf_, 0.0), e_, (h_[0], h_[1]), (t_[0], t_[1])) < B['shoeW'] * 0.5 + 0.03:
                bad.append(f'chair: a spoke of the base runs under the {"right" if nm == "R" else "left"} shoe')
                break
    its = L['items']
    for a, qa in its.items():
        if not (D['near'] < qa['f'] < D['far'] and abs(qa['s']) < D['half']):
            bad.append(f'{a}: off the desk top')
        if abs(qa['y'] - D['top']) > 1e-6:
            bad.append(f'{a}: not standing on the desk top')
        ra = BY_HAND.get(a, (0, 0.5))[1] * B['hand'] / 2
        for b2, qb in its.items():
            if a < b2:
                rb = BY_HAND.get(b2, (0, 0.5))[1] * B['hand'] / 2
                if math.hypot(qa['f'] - qb['f'], qa['s'] - qb['s']) < ra + rb:
                    bad.append(f'{a} and {b2} stand inside each other')
        kbx = (kb['f'] - kb['d'] / 2 - ra, kb['f'] + kb['d'] / 2 + ra, kb['w'] / 2 + ra)
        if kbx[0] < qa['f'] < kbx[1] and abs(qa['s']) < kbx[2]:
            bad.append(f'{a}: stands on the keyboard')
    o = R.order
    # layer order, from the 3D model alone: whatever hides part of a piece along the camera's line is drawn after
    # it (owner, 11 Dec: "I can see the feet of the character behind the chair"; "the foot in front of the chair")
    for a_, b_, n_ in O.violations(o, R.need, R.fixed):
        if 0 < n_ < 3:
            continue      # a sliver at an edge (a thigh over the seat's rim): below what the eye sees
        bad.append(f'order: {b_} hides part of {a_} but is drawn under it' + (f' ({n_} points)' if n_ else ''))
    # the desk is one box: its legs and panel hang under the top and are drawn before it, in every view (owner,
    # 11 Dec: "the vertical poles of the table ... should be behind the tabletop, not in front of it")
    if 'desk-top' in o:
        # what stands on the top is drawn after it: a screen drawn under the top sank behind the desk (owner, 11
        # Dec: "The monitor jumped to be behind the table")
        for n_ in o[:o.index('desk-top')]:
            if n_ in ('monitor', 'stand', 'keyboard', 'laptop', 'lid') or n_ in L['items']:
                bad.append(f'order: {n_} stands on the desk top but is drawn under it')
        for n_ in o[o.index('desk-top') + 1:]:
            if n_.startswith('desk-leg') or n_ == 'desk-panel':
                bad.append(f'order: {n_} drawn over the desk top it hangs under')
    # four legs, one under each corner of the top, the panel between the far two (no leg stands out in front of it)
    lg = [p_ for p_ in R.pieces if p_.name.startswith('desk-leg')]
    ins = 0.15 * 0.06 * (D['far'] - D['near']) + 1e-6
    corners = {(fe, se) for fe in (D['near'], D['far']) for se in (-D['half'], D['half'])}
    for p_ in lg:
        f_, s_ = _span(p_.vols[0], 0), _span(p_.vols[0], 1)
        hit = [c for c in corners if min(abs(f_[0] - c[0]), abs(f_[1] - c[0])) <= ins
               and min(abs(s_[0] - c[1]), abs(s_[1] - c[1])) <= ins]
        if not hit:
            bad.append(f'desk: {p_.name} is not under a corner of the top')
        corners -= set(hit[:1])
    pn = [p_ for p_ in R.pieces if p_.name == 'desk-panel']
    if lg and pn and _span(pn[0].vols[0], 0)[1] < max(_span(p_.vols[0], 0)[1] for p_ in lg) - 0.25 * 0.06 * (D['far'] - D['near']):
        bad.append('desk: the panel is set back from the far legs, which stand out in front of it')
    # hanging hair lies on the back, under both shoulders and sleeves while the face shows (owner, 11 Dec: "her hair
    # that is behind everything, still appearing on top of the short sleeve of her shirt")
    if 'hair' in o:
        for n_ in ('upperR', 'upperL', 'torso'):
            if n_ in o and o.index(n_) < o.index('hair'):
                bad.append(f'order: the hanging hair drawn over {n_}')
    for a_, b_, n_ in R.broken:
        if n_ >= 3:
            bad.append(f'order: {a_} and {b_} hide each other (cut one of them in two)')
    # nothing passes through anything: a chair back through a back, thighs through the desk, the seat through legs
    body_ = ('legs', 'thighs', 'torso', 'torso-up', 'head', 'upperR', 'upperL', 'foreR', 'foreL')
    furn = [p_.name for p_ in R.pieces if p_.name not in body_ and p_.name != 'held']
    pairs = [(b_, f_) for b_ in body_ for f_ in furn]
    for a_, b_, dp in O.passes(R.pieces, pairs, margin=0.06):
        if (a_.startswith('fore') and b_ in ('keyboard', 'laptop', 'desk-top')) or \
                (a_ in ('legs', 'thighs', 'torso') and b_ in ('seat', 'seat-sides')):
            continue      # what the body rests on: hands on the keys, forearms on the desk, thighs on the seat
        bad.append(f'{a_} passes {dp:.2f} hu through {b_}')
    # the monitor's stand stands on the desk top, inside its edges
    if device == 'monitor':
        for q in stand_corners(L['monitor']):
            if not D_in(D, q):
                bad.append('stand: the monitor foot goes past the desk top\'s edge')
                break
    else:
        P_ = L['laptop']
        if not (D_in(D, (P_['f'] - P_['d'] / 2, P_['w'] / 2)) and D_in(D, (P_['f'] + P_['d'] / 2, -P_['w'] / 2))):
            bad.append('laptop: goes past the desk top\'s edge')
        r_ = P_['d'] / P_['w']
        lr = L['lid']['h'] / P_['d']
        if not (0.6 <= r_ <= 0.78 and 0.9 <= lr <= 1.1 and 95 <= L['lid']['open'] <= 120):
            bad.append(f'laptop: not a real laptop\'s proportions (depth/width {r_:.2f}, lid/depth {lr:.2f})')
    # typing arms: the elbow under the shoulder and beside the body, not across the chest
    for nm in 'RL':
        if R.parts and nm == 'R' and any(p_[0] == 'held' for p_ in R.parts):
            continue
        sh_, el_ = J['sh' + nm], J['elbow' + nm]
        fwd = math.degrees(math.atan2(el_[0] - sh_[0], el_[2] - sh_[2]))
        if fwd > 30 or abs(el_[1]) < abs(sh_[1]) - 0.05:
            bad.append(f'arm {nm}: the upper arm does not hang at the side (elbow {fwd:.0f} degrees forward)')
    return bad


def view_report(build='pop', device='monitor'):
    """for every named view: how much of the face and of the screen it shows, and whether the screen hides the face.
    A shot that must show both needs face >= 0.3 and screen >= 0.3: no single camera does that for a monitor straight
    in front of the person, which is why the old flat desk had to cheat. Use two shots (a three-quarter on the face,
    an over-shoulder on the screen) or `device='laptop'` seen from the side."""
    out = []
    for name, (yw, pt) in VIEWS.items():
        cam = Cam(0, 0, 100, yw, pt)
        L = layout(device=device, build=build, cheat=VIEW_CHEAT.get(name, 0.0))
        out.append((name, round(face_seen(cam), 2), round(screen_seen(cam, device, L), 2)))
    return out


def _check_views(b, dv, holds):
    """one build at one device, in every view and with every held thing (check_all)"""
    bad = []
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 600, 600)
    for v in VIEWS:
        for hk in holds:
            R = draw(cairo.Context(surf), 300, 560, 420, build=b, view=v, device=dv, holding=hk, items=('mug', 'phone'))
            bad += [f'{b} {dv} {v} {hk and hk[0]}: {p}' for p in R.problems]
            if hk:
                held = [p[1] for p in R.parts if p[0] == 'held']
                bad += [f'{b} {dv} {v} {hk[0]}: {p}' for p in grip_problems(R.rig, held[0] if held else None, hk)]
    return bad


def _check_hand_size(builds):
    """the held hand is as big as the mitten on the other arm, for every build (owner, 14 Dec); with its self-test"""
    global HAND_3D
    bad = []
    for b in builds:
        bad += hand_size_problems(b)
    keep, HAND_3D = HAND_3D, 1.0
    if not hand_size_problems('pop-sam'):
        bad.append('self-test: a held hand smaller than the mitten (13 Dec size) was not caught')
    HAND_3D = keep
    return bad


def _check_covers():
    """a held thing and its hand never cover the arm or the body where those are in front (owner, 14 Dec); with its
    self-test, and the coffee shot's own frame"""
    bad = []
    for k_, h_, y_ in (('mug', 'body', -45), ('mug', 'handle', -45), ('can', None, 15), ('phone', None, -45)):
        bad += cover_problems(k_, h_, y_)
    HD.COVER_ON = False
    if not cover_problems('mug', 'body', -45):
        bad.append('self-test: a mug drawn over the sleeve in front of it was not caught')
    HD.COVER_ON = True
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 600, 600))
    # the coffee shot's own frame (desk reel, t=7.5: pop-sam, yaw 36, pitch 14, mug by the handle) and the song's
    # mug shot by the body: every grip must pass there
    for how_ in ('handle', 'body'):
        R = draw(ctx, 300, 560, 420, build='pop-sam', yaw=36, pitch=14, holding=('mug', how_), expr='enjoy')
        hd = [p_[1] for p_ in R.parts if p_[0] == 'held']
        for p in (grip_problems(R.rig, hd[0], ('mug', how_)) if hd else ['held: nothing was drawn']):
            bad.append(f'coffee frame ({how_}): {p}')
    return bad


def _check_arm_gaps(b_):
    """no sliver of the room between an arm and the body while the front shows (the orbit shot's frame, t=2.5, included)"""
    bad = []
    for v_ in [v for v, (yw, _) in VIEWS.items() if yw > 0] + [(21.4, 12.3)]:
        s3 = cairo.ImageSurface(cairo.FORMAT_ARGB32, 600, 600)
        kw = dict(view=v_) if isinstance(v_, str) else dict(yaw=v_[0], pitch=v_[1], items=('mug', 'phone'))
        R = draw(cairo.Context(s3), 300, 560, 420, build=b_, **kw)
        R.surface = s3
        gp = arm_gaps(R)
        if gp and gp[0] >= 6:
            bad.append(f'{b_} {v_}: the room shows between an arm and the body ({gp[0]} px at {gp[1]})')
    return bad


def _check_orders():
    """the layer orders and the desk film's own mistakes: every one of them must still be caught"""
    bad = []
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 600, 600))
    # a screen turned to the camera, a mug off the palm
    R = draw(ctx, 300, 560, 420, view='three-quarter', cheat=170)
    if not any(p.startswith('screen: turned') for p in R.problems):
        bad.append('self-test: a monitor that faces the camera, not the person, was not caught')
    # a wrong layer order: the seat sides drawn under the legs they hide from behind (owner, 11 Dec)
    R = draw(ctx, 300, 560, 420, view='over-shoulder')
    if 'seat-sides' in R.order and 'legs' in R.order:
        R.order = [n for n in R.order if n != 'seat-sides']
        R.order.insert(0, 'seat-sides')
        if not any(p.startswith('order:') for p in check(R)):
            bad.append('self-test: seat sides drawn under the feet they stand in front of were not caught')
    # a desk leg drawn over the top, a leg away from its corner, the panel set back behind the far legs' faces
    R = draw(ctx, 300, 560, 420, view='side')
    o_ = list(R.order)
    R.order = [n for n in o_ if n != 'desk-leg0'] + ['desk-leg0']
    if not any('desk-leg0 drawn over the desk top' in p for p in check(R)):
        bad.append('self-test: a desk leg drawn over the top was not caught')
    R.order = o_
    lg = [p_ for p_ in R.pieces if p_.name == 'desk-leg0'][0]
    D_ = R.L['desk']
    lg.vols = [O.box(D_['near'] + 0.3, D_['near'] + 0.4, -D_['half'] + 0.3, -D_['half'] + 0.4, D_['top'], D_['floor'])]
    if not any('desk-leg0 is not under a corner' in p for p in check(R)):
        bad.append('self-test: a desk leg away from the corner was not caught')
    R = draw(ctx, 300, 560, 420, view='side')
    pn = [p_ for p_ in R.pieces if p_.name == 'desk-panel'][0]
    D_ = R.L['desk']
    lt = 0.06 * (D_['far'] - D_['near'])
    pn.vols = [O.box(D_['far'] - 2 * lt, D_['far'] - 1.6 * lt, -D_['half'] + lt, D_['half'] - lt, D_['top'], D_['floor'])]
    if not any('panel is set back' in p for p in check(R)):
        bad.append('self-test: a panel set back behind the far legs was not caught')
    # the base turned the old way (a spoke at 18 degrees, under the right shoe) must be caught
    R = draw(ctx, 300, 560, 420, view='over-shoulder')
    R.L['chair'] = dict(R.L['chair'], spin=90.0)
    if not any('runs under the' in p for p in check(R)):
        bad.append('self-test: a spoke of the chair base under a shoe was not caught')
    # the orbit shot's frame where the monitor sank behind the desk (t=1.5: yaw 32.5, pitch 12.75): a screen drawn
    # under the top must be caught
    R = draw(ctx, 300, 560, 420, build='pop-sam', yaw=32.5, pitch=12.75, items=('mug', 'phone'))
    R.order = ['monitor'] + [n for n in R.order if n != 'monitor']
    if not any('monitor stands on the desk top but is drawn under it' in p for p in check(R)):
        bad.append('self-test: a monitor drawn under the desk top was not caught')
    # the old drawing, with no cloth between a far arm and the body, is caught there
    F.ARM_WEB = False
    try:
        s3 = cairo.ImageSurface(cairo.FORMAT_ARGB32, 600, 600)
        R = draw(cairo.Context(s3), 300, 560, 420, build='pop-sam', yaw=48, pitch=14)
        R.surface = s3
        gp = arm_gaps(R)
        if not gp or gp[0] < 6:
            bad.append('self-test: the room seen between a far arm and the body was not caught')
    finally:
        F.ARM_WEB = True
    # long hair drawn over a sleeve while the face shows
    R = draw(ctx, 300, 560, 420, build='pop-iris', view='side')
    if 'hair' not in R.order:
        bad.append('self-test: long hanging hair is not its own layer in the side view')
    else:
        R.order = [n for n in R.order if n != 'hair'] + ['hair']
        if not any('hanging hair drawn over' in p for p in check(R)):
            bad.append('self-test: hanging hair drawn over a sleeve was not caught')
    # from behind, long hair covers the back of the head down to the nape (owner, 11 Dec: "her head is appearing
    # below the hair ... She looks like a little bald"): no skin at the back of the head
    s2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, 600, 600)
    c2 = cairo.Context(s2)
    R = draw(c2, 300, 560, 420, build='pop-iris', view='behind')
    hx, hy = R.rig.screen('headC')
    pal = R.rig.st['palette']
    falls = F.hexc(pal['hair'])         # laid over the head and the back, it has the hair's own colour (not its shade)
    s2.flush()
    d2, sd = s2.get_data(), s2.get_stride()
    for dy in (0.0, 0.5, 0.8):
        px, py = int(hx), int(hy + dy * R.rig.st['build']['headRy'] * R.rig.k)
        b_, g_, r_ = d2[py * sd + px * 4: py * sd + px * 4 + 3]
        if abs(r_ / 255 - falls[0]) + abs(g_ / 255 - falls[1]) + abs(b_ / 255 - falls[2]) > 0.03:
            bad.append('self-test: the back of a long-haired head seen from behind is not covered by its hair')
            break
    # a monitor stand past the desk's far edge
    R = draw(ctx, 300, 560, 420, view='side')
    R.L['desk'] = dict(R.L['desk'], far=R.L['monitor']['f'] + 0.02)
    if not any(p.startswith('stand:') for p in check(R)):
        bad.append('self-test: a monitor stand past the desk edge was not caught')
    # a laptop with a short lid
    R = draw(ctx, 300, 560, 420, view='side', device='laptop')
    R.L['lid'] = dict(R.L['lid'], h=R.L['laptop']['d'] * 0.6)
    if not any(p.startswith('laptop: not a real') for p in check(R, device='laptop')):
        bad.append('self-test: a laptop with a short lid was not caught')
    # a phone turned away from the eyes
    R = draw(ctx, 300, 560, 420, view='three-quarter', holding=('phone', None))
    hd = [p_[1] for p_ in R.parts if p_[0] == 'held']
    if hd and hd[0].get('screen_normal') is not None:
        h2 = dict(hd[0])
        h2['screen_normal'] = tuple(-v for v in h2['screen_normal'])
        if not any('phone screen' in p for p in grip_problems(R.rig, h2, ('phone', None))):
            bad.append('self-test: a phone turned away from the eyes was not caught')
    else:
        bad.append('self-test: the phone grip recorded no screen direction')
    R = draw(ctx, 300, 560, 420, view='three-quarter', holding=('mug', 'body'))
    out = dict(R.parts[0][1]) if R.parts else {}
    if out:
        out['axis'] = (out['axis'][0], out['palm3'][1] + 0.3 * out['side'], out['axis'][2])
        if not any('outside of the hand' in p for p in grip_problems(R.rig, out, ('mug', 'body'))):
            bad.append('self-test: a mug held on the outside of the hand was not caught')
    held = dict(box=(R.rig.p['x'] + 400, 0, 40, 40), palm=R.rig.screen('handR'))
    if not grip_problems(R.rig, held, ('mug', 'body')):
        bad.append('self-test: a mug far from the palm was not caught')
    return bad


def _run_part(job):
    """one part of check_all, in a process of its own: (function, arguments)"""
    fn, args = job
    return fn(*args)


def check_all(builds=('pop', 'pop-sam', 'pop-iris', 'chunky', 'cute'), devices=('monitor', 'laptop'),
              holds=(None, ('mug', 'body'), ('mug', 'handle'), ('can', None), ('phone', None), ('pen', None))):
    """every build x view x device x hold drawn off-screen and checked, side by side on every core; returns the problems"""
    from . import style
    import multiprocessing
    import os
    if not getattr(look, '_loaded_for_check', False):
        style.load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'examples', 'blank', 'brand.json'))
    jobs = [(_grip_selftests, ()), (_check_hand_size, (builds,)), (_check_covers, ()), (_check_orders, ())]
    jobs += [(_check_arm_gaps, (b,)) for b in builds]
    jobs += [(_check_views, (b, dv, (hk,))) for hk in reversed(holds) for dv in devices for b in builds]
    with multiprocessing.Pool() as pool:
        return sum(pool.map(_run_part, jobs, chunksize=1), [])


def _grip_selftests():
    """each hand check must fail on the picture it was written against"""
    bad = []
    R = draw(cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 600, 600)), 300, 560, 420, build='pop-sam', yaw=36,
             pitch=14, holding=('mug', 'body'), expr='enjoy')
    held = [p_[1] for p_ in R.parts if p_[0] == 'held'][0]
    hd = held['hand']

    def caught(h2, obj, words, **kw):
        need = dict(GRIP_NEED[('mug', 'body')])
        need.update(kw)
        return any(words in p for p in HD.problems(h2, obj, 'mug', forearm=held['fd'], **need))
    import copy
    # the 13 Dec frame: the hand points up and diagonal while its fingers go round the mug level
    h2 = copy.deepcopy(hd)
    up = HD._n(h2.d * math.cos(math.radians(40)) + HD.UP * math.sin(math.radians(40)))
    h2.set_frame(h2.W, up, h2.t)
    if not caught(h2, held['obj'], 'off level'):
        bad.append('self-test: a hand pointing up past fingers that go round level was not caught')
    # fingers bent the wrong way: the knuckle pulled back to keep them level under a raised hand
    h2 = copy.deepcopy(hd)
    h2.f['index'][0] = -40
    if not caught(h2, held['obj'], 'bends -40'):
        bad.append('self-test: a finger bent backward at the knuckle was not caught')
    # a finger through the mug
    h2 = copy.deepcopy(hd)
    h2.f['middle'] = [70, 90, 60]
    if not caught(h2, held['obj'], 'into the thing'):
        bad.append('self-test: a finger through the mug was not caught')
    # the mug off the palm (floating beside the hand)
    o2 = copy.deepcopy(held['obj'])
    for part in o2.parts:
        if hasattr(part, 'base'):
            part.base = part.base + h2.n * hd.L * 0.3
        if hasattr(part, 'p'):
            part.p = [q + h2.n * hd.L * 0.3 for q in part.p]
    if not caught(copy.deepcopy(hd), o2, 'off the thing'):
        bad.append('self-test: a mug off the palm was not caught')
    # a wrist bent past its range
    h2 = copy.deepcopy(hd)
    h2.set_frame(h2.W, HD._rot(h2.d, h2.t, -85), h2.t)
    if not caught(h2, None, 'wrist bends'):
        bad.append('self-test: a wrist bent past its range was not caught')
    return bad


def cover_problems(kind='mug', how='body', yaw=-45, build='pop-sam'):
    """Layer order of a held thing against the body (owner, 14 Dec: "some hands in front when should be behind, some
    mugs in front when should be behind, arm"): the person is drawn, then the thing in hand; every pixel where the
    trace finds the sleeve, an arm, the torso or the head in front must be left exactly as the body drew it."""
    st = _st(build)
    p = F.named('stand', st, yaw=yaw)
    p['armR'], p['handR'] = held_arm(kind, how, standing=True)
    p['pitch'] = 10
    probe = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4))
    r0 = F.person(probe, 0, 0, 600, st, p, yaw=yaw, expr='happy')
    p['armR'] = dict(p['armR'], hand_dir=aim_hand(r0, kind, how))
    r0 = F.person(probe, 0, 0, 600, st, p, yaw=yaw, expr='happy')
    hx, hy = r0.screen('handR')
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 800, 800)
    ctx = cairo.Context(surf)
    C.rect(ctx, 0, 0, 800, 800, (1, 1, 1, 1))
    rig = F.person(ctx, 400 - hx, 400 - hy, 600, st, p, yaw=yaw, expr='happy')
    surf.flush()
    before = np.frombuffer(bytes(surf.get_data()), np.uint8).reshape(800, -1, 4)[:, :800].copy()
    HD.LAST_COVER = None
    hold(ctx, rig, kind, 'R', how=how)
    surf.flush()
    after = np.frombuffer(bytes(surf.get_data()), np.uint8).reshape(800, -1, 4)[:, :800]
    lc = HD.LAST_COVER
    if lc is None:
        return [f'order: the held {kind} was drawn over the body without a cover']
    G, m = lc['grid'], lc['mask']
    ys, xs = np.nonzero(m < 0.01)
    X, Y = xs + G.x0, ys + G.y0
    ok = (X >= 0) & (X < 800) & (Y >= 0) & (Y < 800)
    X, Y = X[ok], Y[ok]
    if len(X) < 50:
        return [f'order self-test: nothing of the body is in front of the held {kind} at yaw {yaw}']
    diff = np.abs(after[Y, X].astype(int) - before[Y, X].astype(int)).max(axis=1)
    bad = float((diff > 8).mean())
    return [f'order: the held {kind} is drawn over the body where the body is in front ({bad:.0%} of it)'] if bad > 0.02 else []


def hand_size_problems(build='pop-sam', yaws=(50, 15), kind='mug', how='body', lo=0.8, hi=1.25):
    """The held 3D hand is as big as the figure's mitten (owner, 14 Dec: "His right hand is smaller than his left
    hand"): its traced area on screen, from the side and three-quarter views, is lo..hi times the mitten's area
    (an ellipse of half axes 0.5 and 0.34 x handW hand lengths, figure.draw_hand)."""
    st = _st(build)
    bad = []
    for yw in yaws:
        p = F.named('stand', st, yaw=yw)
        p['armR'], p['handR'] = held_arm(kind, how, standing=True)
        p['pitch'] = 10
        probe = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4))
        r0 = F.person(probe, 0, 0, 1000, st, p, yaw=yw)
        p['armR'] = dict(p['armR'], hand_dir=aim_hand(r0, kind, how))
        rig = F.person(probe, 500, 900, 1000, st, p, yaw=yw)
        hd = held_place(rig, kind, how)['hand']
        cam = Cam(rig.p['x'], rig.p['y'], rig.k, yw, 10)
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1000, 1000)
        HD.render(cairo.Context(surf), cam, hd, occluders=[], col=(0, 0, 0, 1), ink=(0, 0, 0, 1))
        surf.flush()
        a = np.frombuffer(bytes(surf.get_data()), np.uint8).reshape(1000, -1, 4)[:, :1000, 3]
        size = st['build']['hand'] * rig.k
        mitten = math.pi * 0.5 * 0.34 * st.get('skin_set', {}).get('handW', 1.0) * size ** 2
        ratio = float((a > 128).sum()) / mitten
        if not lo <= ratio <= hi:
            bad.append(f'hand size {build} yaw {yw}: the held hand is {ratio:.2f} x the mitten on the other arm')
    return bad


def pen_problems(hd, pen):
    """A pen held to write: its point stands out past every finger and points down, and the pads of the thumb and the
    index finger press on it from two sides (it used to be held between straight fingers with its point hidden)"""
    bad = []
    L = hd.L
    ax = HD._n(pen.a - pen.b)                     # from the back end to the point
    if ax[2] < 0.15:
        bad.append('held pen: its point does not point down')
    ends = [hd.finger(nm)[0][3] for nm in HD.ORDER] + [hd.thumb()[0][3]]
    out = min(float(np.dot(pen.a - e, ax)) for e in ends)
    if out < 0.1 * L:
        bad.append(f'held pen: its point stands {out / L * 100:.0f}% of a hand past the fingers (at least 10)')
    sides = []
    for nm, (p, r) in (('index finger', hd.finger('index')), ('thumb', hd.thumb())):
        q = np.linspace(p[2], p[3], 9)
        gap = float((pen.sdf(q) - r[2]).min())
        if gap > 0.03 * L:
            bad.append(f'held pen: the {nm} is {gap / L * 100:.0f}% of a hand off it')
        m = q[int(np.argmin(pen.sdf(q)))] - pen.b
        sides.append(HD._n(m - ax * float(np.dot(m, ax))))
    if float(np.dot(*sides)) > 0.35:
        bad.append('held pen: the thumb and the index finger press on the same side')
    return bad


def grip_problems(rig, held, how):
    """A held thing: it must be drawn, within a palm's reach of the palm, on the inside of the hand, and held by ONE
    hand whose palm, knuckles and fingers agree (motionkit.hands.problems: fingers from the knuckle line, bending
    only toward the palm and inside their range, nothing through the thing, the palm against it, the fingers and the
    thumb touching it, the wrist inside its range, the hand level round an upright mug or can); a phone's screen
    faces the eyes"""
    if held is None:
        return ['held: nothing was drawn']
    bad = []
    x, y, w, h = held['box']
    px, py = held['palm']
    reach = rig.st['build']['hand'] * rig.k * 1.6
    cx, cy = x + w / 2, y + h / 2
    if math.hypot(px - cx, py - cy) > reach + max(w, h) / 2:
        bad.append(f'held: the thing is {math.hypot(px - cx, py - cy):.0f} px from the palm')
    if 'axis' in held and 'palm3' in held:
        # held inward: the thing's middle is on the body's side of the palm, never outside the hand
        if (held['axis'][1] - held['palm3'][1]) * held['side'] > -0.02:
            bad.append('held: the thing is on the outside of the hand (held outward, not inward)')
    kind = held.get('kind') or how[0]
    if held.get('hand') is None:
        bad.append('held: no hand holds it (a held thing needs motionkit.hands)')
    else:
        need = GRIP_NEED.get((kind, how[1] if kind == 'mug' else None), {})
        bad += [f'held {p}' for p in HD.problems(held['hand'], held.get('obj'), kind, forearm=held.get('fd'), **need)]
    if kind == 'pen' and held.get('hand') is not None:
        bad += pen_problems(held['hand'], held['obj'])
    if kind == 'phone':
        c_, n_ = held.get('c3'), held.get('screen_normal')
        if c_ is not None and n_ is not None:
            hc = rig.J['headC']
            to = tuple(hc[i] - c_[i] for i in range(3))
            tl = math.sqrt(sum(v * v for v in to)) or 1.0
            if sum(n_[i] * to[i] for i in range(3)) / tl < math.cos(math.radians(CHEAT_MAX)):
                bad.append('held: the phone screen does not face the eyes')
    return bad


# ------------------------------------------------------------------------------------------------- sheets
def _sheet_style(brand=None):
    import os
    from . import style
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    style.load(brand or os.path.join(root, 'examples', 'blank', 'brand.json'))


def _label(ctx, x, y, s_, size=22, col=None):
    ctx.select_font_face('Sans', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    ctx.set_source_rgba(*(col or (0.1, 0.1, 0.12, 1)))
    ctx.move_to(x, y); ctx.show_text(s_)


def _demo_screen(c, w, h):
    s = look.S()
    C.rect(c, 0, 0, w, h * 0.12, s.col('primary'))
    for i in range(6):
        C.rect(c, w * 0.06, h * (0.2 + i * 0.12), w * (0.3 + 0.5 * ((i * 37) % 7) / 7), h * 0.06, C.alpha(s.paper, 0.75), h * 0.02)
    C.rect(c, w * 0.72, h * 0.62, w * 0.2, h * 0.2, _tone('alarm'), h * 0.03)


def sheet(path, brand=None, build='pop-sam', cell=(900, 760), views=None, devices=('monitor', 'laptop'), holding=None):
    """every view (columns) x device (rows) at full size, each with its problems written under it"""
    _sheet_style(brand)
    views = views or list(VIEWS)
    cw, ch = cell
    W_, H_ = cw * len(views), (ch + 70) * len(devices)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W_, H_)
    ctx = cairo.Context(surf)
    s = look.S()
    C.rect(ctx, 0, 0, W_, H_, s.col('paper'))
    for j, dv in enumerate(devices):
        for i, v in enumerate(views):
            x0, y0 = i * cw, j * (ch + 70)
            ctx.save(); ctx.rectangle(x0, y0, cw, ch); ctx.clip()
            C.rect(ctx, x0, y0, cw, ch, _tone('wall'))
            C.rect(ctx, x0, y0 + ch * 0.62, cw, ch * 0.38, _tone('floor'))
            R = draw(ctx, x0 + cw * 0.42, y0 + ch * 0.86, ch * 0.78, build=build, view=v, device=dv,
                     items=('mug', 'phone'), screen=_demo_screen, t=0.0, holding=holding)
            ctx.restore()
            cam = R.cam
            _label(ctx, x0 + 14, y0 + ch + 28, f'{dv} · {v} (yaw {cam.yaw}, pitch {cam.pitch})', 22)
            msg = 'OK' if not R.problems else '; '.join(R.problems)[:90]
            _label(ctx, x0 + 14, y0 + ch + 56, f'face {face_seen(cam):.2f}  screen {screen_seen(cam, dv, R.L):.2f}  {msg}', 18,
                   (0.1, 0.45, 0.2, 1) if not R.problems else (0.75, 0.1, 0.1, 1))
    surf.write_to_png(path)
    return path


def grips_sheet(path, brand=None, build='pop-sam', yaws=(90, 50, 15, -45, -100), cell=380, zoom=4):
    """every held thing (rows) at every angle (columns: front, three-quarter, side, three-quarter back, back), each
    twice: at film size, and a crop of the hand at `zoom` times, drawn at that size (not scaled up). Under each, the
    grip's problems (motionkit.hands.problems via grip_problems) or OK."""
    _sheet_style(brand)
    st = _st(build)
    kinds = [('mug', 'body'), ('mug', 'handle'), ('can', None), ('bottle', None), ('phone', None), ('pen', None)]
    W_, H_ = 2 * cell * len(yaws), (cell + 34) * len(kinds)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W_, H_)
    ctx = cairo.Context(surf)
    s = look.S()
    C.rect(ctx, 0, 0, W_, H_, s.col('paper'))
    for j, (kind, how) in enumerate(kinds):
        for i, yw in enumerate(yaws):
            x0, y0 = 2 * i * cell, j * (cell + 34)
            height = cell * 1.45
            p = F.named('stand', st, yaw=yw)
            p['armR'], p['handR'] = held_arm(kind, how, standing=True)
            p['pitch'] = 10
            probe = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4))
            r0 = F.person(probe, 0, 0, height, st, p, yaw=yw, expr='happy')
            p['armR'] = dict(p['armR'], hand_dir=aim_hand(r0, kind, how))
            r0 = F.person(probe, 0, 0, height, st, p, yaw=yw, expr='happy')
            hx, hy = r0.screen('handR')
            px, py = cell * 0.5 - hx, cell * 0.58 - hy
            behind = held_behind(r0)
            res = {}

            def scene(c_):
                if behind:
                    rig = F.person(probe, px, py, height, st, p, yaw=yw, expr='happy')
                    res['out'] = hold(c_, rig, kind, 'R', how=how, fingers=False)
                    F.person(c_, px, py, height, st, p, yaw=yw, expr='happy')
                else:
                    rig = F.person(c_, px, py, height, st, p, yaw=yw, expr='happy')
                    res['out'] = hold(c_, rig, kind, 'R', how=how)
                res['rig'] = rig
            for panel, z in ((0, 1.0), (1, float(zoom))):
                ox = x0 + panel * cell
                ctx.save(); ctx.rectangle(ox, y0, cell, cell); ctx.clip()
                C.rect(ctx, ox, y0, cell, cell, _tone('wall') if panel == 0 else C.mixc(_tone('wall'), s.paper, 0.4))
                ctx.translate(ox + cell * 0.5, y0 + cell * (0.58 if panel == 0 else 0.5))
                ctx.scale(z, z)
                ctx.translate(-cell * 0.5, -cell * 0.58)
                scene(ctx)
                ctx.restore()
            probs = grip_problems(res['rig'], res['out'], (kind, how))
            name = f'{kind}{" by " + how if how else ""}'
            _label(ctx, x0 + 10, y0 + cell + 22, f'{name} · yaw {yw} · right: {zoom}x  ' + ('OK' if not probs else probs[0][:70]),
                   16, (0.1, 0.45, 0.2, 1) if not probs else (0.75, 0.1, 0.1, 1))
    surf.write_to_png(path)
    return path


if __name__ == '__main__':
    import argparse, sys
    ap = argparse.ArgumentParser(description='a person at a desk in one 3D frame: sheets and checks')
    ap.add_argument('--sheet', help='every view x device at full size')
    ap.add_argument('--grips', help='every held thing at every angle')
    ap.add_argument('--build', default='pop-sam')
    ap.add_argument('--check', action='store_true', help='every build x view x device x hold, checked')
    a = ap.parse_args()
    if a.sheet:
        print(sheet(a.sheet, build=a.build))
    if a.grips:
        print(grips_sheet(a.grips, build=a.build))
    if a.check or not (a.sheet or a.grips):
        _sheet_style()
        for n, f_, s_ in view_report(a.build):
            print(f'{n:20s} face {f_:.2f} screen {s_:.2f}')
        bad = check_all()
        print('\n'.join(bad) if bad else 'workdesk: every build, view, device and grip passes')
        sys.exit(1 if bad else 0)
