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
* Layer order is decided from the geometry, not by hand: what is nearer the lens is drawn later, the desk top goes
  over the legs and under the forearms, the chair's back over or under the body by the side the camera is on.
* A screen is mapped with ONE affine matrix (the camera is orthographic, like the people), so a picture on it never
  shimmers; `screen=` draws the film's picture in the screen's own flat box.
"""
import math
from contextlib import contextmanager
import cairo
from . import core as C
from . import look
from . import figure as F

# ------------------------------------------------------------------------------------------------- sizes
REAL_CM = {          # real-world sizes (cm) for an adult of 170 cm, for the ratio checks and the doc
    'person': 170, 'hand': 19, 'desk_h': 74, 'desk_d': 70, 'desk_w': 140, 'seat_h': 46, 'chair_back': 50,
    'monitor_w': 53, 'monitor_h': 30, 'eye_to_screen': 65, 'keyboard_w': 44, 'keyboard_d': 14, 'mouse': 11,
    'laptop_w': 32, 'laptop_d': 22, 'mug_h': 9.5, 'mug_d': 8.2, 'can_h': 12.2, 'can_d': 6.6, 'bottle_h': 22,
    'bottle_d': 6.6, 'phone_h': 15, 'phone_w': 7.2,
}
# things held in the hand are sized by the hand (its length, wrist to fingertips): the same mug on the desk and in
# the hand. Real ratios (REAL_CM / hand: a mug 0.50 x 0.43) times 1.4, because the kit's mitten hand is chunkier
# than a real one: at real size a mug disappears inside the fist (seen on the grips sheet, 11 Dec).
BY_HAND = {'mug': (0.78, 0.66), 'can': (0.98, 0.53), 'bottle': (1.62, 0.53), 'phone': (1.08, 0.52),
           'laptop': (1.75, 1.20), 'mouse': (0.58, 0.32), 'keyboard': (2.3, 0.72)}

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


def layout(build='pop', device='monitor', pose='sit-type', items=('mug',), cheat=0.0):
    """Where everything stands around this body, in its own frame (f, s, y) in head units (y up is negative).
    Derived from the solved seated rig, so it fits every build: returns a dict of boxes and points."""
    st = _st(build)
    B = st['build']
    u = cm(st)
    rig = F.Rig(st, F.named(pose, st), 1.0)
    J = rig.J
    hand = B['hand']
    E, W, Hd = J['elbowR'], J['wristR'], J['handR']
    L = {}
    # keyboard (or the laptop's base) under the hands; the desk top under that, where the forearms rest
    if device == 'laptop':
        lw, ld = BY_HAND['laptop'][0] * hand, BY_HAND['laptop'][1] * hand
        kb_t = 0.055 * hand
        L['laptop'] = dict(f=Hd[0] + ld * 0.12, s=0.0, w=max(lw, 2 * abs(Hd[1]) + hand * 0.8), d=ld, t=kb_t)
    else:
        kw = max(BY_HAND['keyboard'][0] * hand, 2 * abs(Hd[1]) + hand * 1.6)
        kd = BY_HAND['keyboard'][1] * hand * 0.62
        kb_t = 0.07 * hand
        L['keyboard'] = dict(f=Hd[0] + kd * 0.1, s=0.0, w=kw, d=kd, t=kb_t)
    top = Hd[2] + B['wWrist'] * 0.45 + kb_t          # the desk's top surface (y): the hands rest on the keys
    near = E[0] + 0.35 * (W[0] - E[0])               # the edge the person sits at: under the forearms
    depth = max(REAL_CM['desk_d'] * u, (Hd[0] - near) + hand * 2.6)
    kbw = (L.get('keyboard') or L.get('laptop'))['w']
    # wide enough for the arms' span and for a mug and a phone on each side of the keys (a small build too)
    width = max(REAL_CM['desk_w'] * u, 2 * (B['shW'] + B['upper'] + B['fore']) * 1.05,
                kbw + 2 * (BY_HAND['mug'][1] + BY_HAND['phone'][0] * 0.6) * hand + 0.6 * hand)
    L['desk'] = dict(near=near, far=near + depth, half=width / 2, top=top, slab=0.035 * F.stature(st), floor=0.0)
    # the chair: the seat under the hips at the knee's height, the back behind the torso
    back_f = -max(r[2] - r[3] for r in st['torso']) - 0.05
    seat_top = J['hipR'][2] + B['wThigh'] * 0.5
    L['chair'] = dict(f0=back_f, f1=J['hipR'][0] + B['thigh'] * 0.62, half=B['hipW'] + B['wThigh'] * 0.75,
                      top=seat_top, back_top=J['shR'][2] + B['torso'] * 0.12)
    # the screen: its middle a little under the eyes, about 1.25 arm's lengths in front of them, facing the person
    head = J['headC']
    eye_y = head[2] + B['headRy'] * 0.1
    arm = B['upper'] + B['fore'] + hand
    if device == 'monitor':
        mw, mh = REAL_CM['monitor_w'] * u, REAL_CM['monitor_h'] * u
        mw = max(mw, 2.2 * hand * 1.7)
        mh = mw * 0.5625
        sf = min(head[0] + 1.25 * arm, L['desk']['far'] - 0.12 * depth)
        cy = eye_y + mh * 0.28
        if cy + mh / 2 > top - 0.12 * mh:            # the screen's bottom clears the desk on its stand
            cy = top - 0.12 * mh - mh / 2
        # cheat (degrees, at most CHEAT_MAX): the screen turned off the eye line toward the lens, as a person can
        # still read a screen 30 degrees off; it lets one shot show a three-quarter face and the screen
        L['monitor'] = dict(f=sf, s=0.0, w=mw, h=mh, cy=cy, t=0.035 * mw, bezel=0.03 * mw, rot=math.radians(cheat))
    else:
        lp = L['laptop']
        L['lid'] = dict(f=lp['f'] + lp['d'] / 2, w=lp['w'], h=lp['d'] * 0.95, open=108)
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
def _desk_parts(cam, L, col):
    """the desk as parts: (name, depth, fn). The top slab is one part; legs and the modesty panel are others."""
    D = L['desk']
    s = look.S()
    wood = col
    leg = C.mixc(wood, s.ink, 0.18)
    parts = []
    lt = 0.06 * (D['far'] - D['near'])
    yt, yb = D['top'], D['top'] + D['slab']
    for fs in ((D['near'] + lt * 0.5, D['near'] + lt * 1.5), (D['far'] - lt * 1.5, D['far'] - lt * 0.5)):
        for ss in ((-D['half'] + lt * 0.5, -D['half'] + lt * 1.5), (D['half'] - lt * 1.5, D['half'] - lt * 0.5)):
            q = ((fs[0] + fs[1]) / 2, (ss[0] + ss[1]) / 2, (yb + D['floor']) / 2)
            parts.append((f'leg{len(parts)}', cam.depth((q[0], q[1], -1.0)),
                          lambda ctx, fs=fs, ss=ss: box(ctx, cam, fs[0], fs[1], ss[0], ss[1], yb, D['floor'], leg)))
    # a modesty panel at the far side (it hides the legs from the front, never from the person's side)
    pf = D['far'] - lt * 1.5
    q = (pf, 0.0, -1.0)
    parts.append(('panel', cam.depth(q), lambda ctx: box(ctx, cam, pf - lt * 0.35, pf, -D['half'] + lt * 1.5, D['half'] - lt * 1.5,
                                                         yb, yb + (D['floor'] - yb) * 0.6, C.mixc(wood, s.ink, 0.08))))
    parts.append(('top', None, lambda ctx: box(ctx, cam, D['near'], D['far'], -D['half'], D['half'], yt, yb, wood)))
    return parts


def _chair_parts(cam, L, col):
    Ch = L['chair']
    s = look.S()
    metal = C.mixc(s.ink, s.muted, 0.25)
    cush = C.mixc(col, s.ink, 0.08)
    th = (Ch['f1'] - Ch['f0']) * 0.14
    cf = (Ch['f0'] + Ch['f1']) / 2
    parts = []
    # the post and a five-star base on castors, on the floor
    def base(ctx):
        rr = (Ch['f1'] - Ch['f0']) * 0.62
        for i in range(5):
            a = math.radians(90 + 72 * i)
            e = (cf + rr * math.cos(a), rr * math.sin(a), -0.05)
            C.line(ctx, [cam.p2((cf, 0, -0.08)), cam.p2(e)], metal, max(2, 0.06 * cam.k))
            C.circle(ctx, *cam.p2((e[0], e[1], -0.03)), max(2, 0.05 * cam.k), C.mixc(metal, s.ink, 0.4))
        cylinder(ctx, cam, cf, 0.0, -0.08, 0.045, -0.08 - (Ch['top'] + th), C.mixc(_tone('metal'), s.ink, 0.15))
    parts.append(('base', cam.depth((cf, 0, -1.0)), base))
    parts.append(('seat', None, lambda ctx: box(ctx, cam, Ch['f0'], Ch['f1'], -Ch['half'], Ch['half'], Ch['top'], Ch['top'] + th, cush)))
    bf0, bf1 = Ch['f0'] - th, Ch['f0']
    parts.append(('back', cam.depth((bf0, 0, -1.0)),
                  lambda ctx: box(ctx, cam, bf0, bf1, -Ch['half'] * 0.92, Ch['half'] * 0.92, Ch['back_top'], Ch['top'] - th * 0.6, col)))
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

    def stand(ctx):
        # a plate foot with a thickness, on the desk top, and a neck rising behind the screen into its back
        box(ctx, cam, foot_f - M['w'] * 0.16, foot_f + M['w'] * 0.1, -M['w'] * 0.17, M['w'] * 0.17,
            D['top'] - M['w'] * 0.018, D['top'], C.mixc(body, s.ink, 0.1), rot=rot, pivot=pv)
        box(ctx, cam, neck_f, neck_f + M['w'] * 0.04, -M['w'] * 0.05, M['w'] * 0.05, M['cy'], D['top'] - M['w'] * 0.018,
            C.mixc(body, s.ink, 0.18), rot=rot, pivot=pv)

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
    # the stand is behind the screen (from the person's side) or in front of it (from behind): by depth
    sd = cam.depth(T((neck_f, 0, (M['cy'] + D['top']) / 2)))
    pd = cam.depth(T((f0, 0, M['cy'])))
    return [('stand', sd, stand), ('monitor', pd, panel)], res


def _laptop_parts(cam, L, col, screen, on):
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
    # the lid hinges at the far edge of the base; open 108 degrees leans it back, away from the person
    b = a - math.pi / 2                                   # how far the lid leans back from upright
    e = (math.sin(b), 0.0, -math.cos(b))                  # up the lid, from the hinge to its top edge
    hx = (f1, y0)
    tip = (f1 + Ld['h'] * e[0], y0 + Ld['h'] * e[2])
    lt = P['t'] * 0.55

    def lid(ctx):
        # the lid as a thin slab between the hinge and its top edge; its inner face (the screen) faces the person
        n_in = (-math.cos(b), 0.0, -math.sin(b))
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
    return [('laptop', cam.depth((P['f'], 0, y0)), base),
            ('lid', cam.depth(((hx[0] + tip[0]) / 2, 0, (hx[1] + tip[1]) / 2)), lid)], res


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
        hp = lambda u: (f + math.cos(az) * (r * 0.9 + r * 0.62 * math.sin(u)), s_ + math.sin(az) * (r * 0.9 + r * 0.62 * math.sin(u)),
                        y - h * 0.52 - h * 0.27 * math.cos(u))
        hd = cam.faces((math.cos(az), math.sin(az), 0))
        handle = lambda: C.line(ctx, [cam.p2(hp(i / 16 * math.pi)) for i in range(17)], C.mixc(c, s.ink, 0.12), max(2, 0.16 * r * cam.k * 2.2))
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


_FINGERS = [True]


def _finger(ctx, cam, pts, col, w, ink):
    """one finger along 3D points, only where its outward normal faces the lens; returns the visible run on screen"""
    if not _FINGERS[0]:
        return []
    runs, cur = [], []
    for q, n in pts:
        if cam.faces(n) > -0.08:
            cur.append(cam.p2(q))
        elif cur:
            runs.append(cur); cur = []
    if cur:
        runs.append(cur)
    for run in runs:
        if len(run) < 2:
            continue
        C.line(ctx, run, ink, w + max(2.0, w * 0.22))
        C.line(ctx, run, col, w)
    return runs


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


def _hold(ctx, rig, kind, nm='R', col=None, how=None, t=0.0, pitch=None, fingers=True):
    """Draw a thing held in hand 'R' or 'L' of a person already drawn: the thing, then the fingers that wrap round it
    from OUTSIDE its outline (each finger follows the thing's surface, so where the surface turns away the finger goes
    round the edge and out of sight). kind: 'mug' (how='body' or 'handle'), 'can', 'bottle', 'phone'.
    Returns {'box': the thing's outline on screen, 'fingers': visible finger runs, 'palm': palm point}."""
    _FINGERS[0] = fingers
    st = rig.st
    B = st['build']
    hand = B['hand']
    yaw = rig.p['yaw']
    ph = rig.p.get('pitch', 0.0) if pitch is None else pitch
    root = (rig.p['x'], rig.p['y'])
    cam = Cam(root[0], root[1], rig.k, yaw, ph)
    J = rig.J
    P, Wr = J['hand' + nm], J['wrist' + nm]
    side = 1 if nm == 'R' else -1
    hd, th = rig.T[nm]
    # the palm faces across the hand, toward the thumb's side of the palm normal; the thing sits there
    # the thing sits on the INSIDE of the palm: toward the body's middle and a little forward (owner, 11 Dec: "It is
    # holding the mug outwards and not inwards"); the palm's own normal from the rig pointed outward on some poses
    u = (0.35, -side)
    nh = math.hypot(*u)
    u = (u[0] / nh, u[1] / nh)                             # horizontal direction palm -> thing
    s = look.S()
    skin = F.hexc(st['palette']['skin'])
    ink = s.ink
    fw = B['hand'] * 0.14 * rig.k                          # one finger's thickness on screen
    out = {}
    if kind == 'phone':
        ph_h, ph_w = BY_HAND['phone'][0] * hand, BY_HAND['phone'][1] * hand
        # the phone stands in the palm, its screen toward the person's face
        head = J['headC']
        c = (P[0] + u[0] * ph_w * 0.15, P[1] + u[1] * ph_w * 0.15, P[2] - ph_h * 0.12)
        to = (head[0] - c[0], head[1] - c[1], head[2] - c[2])
        tl = math.sqrt(sum(v * v for v in to)) or 1.0
        nrm = tuple(v / tl for v in to)                      # the screen's normal
        up = (0.0, 0.0, -1.0)
        ax = F.cross(up, nrm); al = math.sqrt(sum(v * v for v in ax)) or 1.0
        ax = tuple(v / al for v in ax)                       # across the phone
        vy = F.cross(nrm, ax)                                # along the phone, up
        corner = lambda a, b, d=0.0: tuple(c[i] + ax[i] * a * ph_w / 2 + vy[i] * b * ph_h / 2 - nrm[i] * d for i in range(3))
        T = ph_w * 0.09
        front = [corner(-1, 1), corner(1, 1), corner(1, -1), corner(-1, -1)]
        back = [corner(-1, 1, T), corner(1, 1, T), corner(1, -1, T), corner(-1, -1, T)]
        body = C.mixc(ink, s.muted, 0.2) if col is None else s.col(col)
        faces = [(nrm, front), (tuple(-v for v in nrm), back[::-1])]
        for i in range(4):
            j = (i + 1) % 4
            e = tuple((front[i][k] + front[j][k]) / 2 - c[k] for k in range(3))
            faces.append((e, [front[i], front[j], back[j], back[i]]))
        for nn, pts in faces:
            if cam.faces(nn) > 1e-4:
                pp = [cam.p2(p) for p in pts]
                look.block(ctx, lambda pp=pp: _poly(ctx, pp), _lit(body, nn, cam), shadow=False)
        if cam.faces(nrm) > 1e-4:
            with on_face(ctx, cam, corner(-0.86, 0.9), corner(0.86, 0.9), corner(-0.86, -0.9), 50, 100) as c2:
                C.rect(c2, 0, 0, 50, 100, C.mixc(_tone('screen'), _tone('glow'), 0.3))
        # fingers: across the back of the phone, the tips curling round its far long edge onto the front
        runs = []
        for i in range(4):
            v = 0.45 - i * 0.28
            pts = []
            for k in range(13):
                a = k / 12
                if a < 0.75:      # along the back, from the near edge to the far edge
                    q = corner(-side * (1.05 - 2.1 * a / 0.75), v, T * 1.6)
                    nn = tuple(-x for x in nrm)
                else:             # round the far edge, ending on the screen's border
                    b = (a - 0.75) / 0.25
                    q = corner(side * (1.05 + 0.04 * math.sin(math.pi * b)), v, T * (1.6 - 2.0 * b))
                    nn = tuple(ax[x] * side * math.cos(math.pi / 2 * b) + nrm[x] * math.sin(math.pi / 2 * b) for x in range(3))
                pts.append((q, nn))
            runs += _finger(ctx, cam, pts, skin, fw * 0.9, ink)
        thumb = [(corner(-side * (1.06 - 0.3 * k / 6), -0.15 + 0.05 * k / 6, -T * 0.3), nrm) for k in range(7)]
        runs += _finger(ctx, cam, thumb, skin, fw, ink)
        pts2 = [cam.p2(p) for p in front + back]
        xs, ys = [p[0] for p in pts2], [p[1] for p in pts2]
        out.update(box=(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)), fingers=runs, palm=cam.p2(P), screen_normal=nrm)
        return out
    hh, dd = BY_HAND['mug' if kind == 'mug' else kind]
    h, r = hh * hand, dd * hand / 2
    by_handle = kind == 'mug' and how == 'handle'
    if by_handle:
        # the handle in the palm: the mug's body on the far side of it, the handle pointing back at the palm
        reach = r * 0.9 + r * 0.62
        cx, cs = P[0] + u[0] * reach, P[1] + u[1] * reach
        az = math.atan2(-u[1], -u[0])
    else:
        cx, cs = P[0] + u[0] * (r + hand * 0.08), P[1] + u[1] * (r + hand * 0.08)
        az = math.atan2(u[1], u[0]) + math.pi * 0.62 * side        # a mug's handle turned away from the palm
    yb = P[2] + h * (0.55 if not by_handle else 0.62)
    info = thing(ctx, cam, kind, cx, cs, yb, hand, col=col, handle_az=az if kind == 'mug' else None, t=t)
    runs = []
    if by_handle:
        # the fingers through and round the handle's bar, crossing it on the lens side
        hp = info['handle']
        for i in range(3):
            y_ = yb - h * (0.38 + 0.13 * i)
            c0 = (hp[0], hp[1])
            pts = _ring(cam, c0, hand * 0.07, y_, az + math.pi * 0.9, az - math.pi * 0.9, 16)
            runs += _finger(ctx, cam, pts, skin, fw * 0.85, ink)
    else:
        # four fingers round the body from the palm's side, outside the surface by half a finger: where the surface
        # turns away they go round the edge (a curl outside the outline), never ending inside it short of the edge
        a_palm = math.atan2(-u[1], -u[0])
        rr = r + fw / rig.k * 0.5
        if fingers and cam.faces((-u[0], -u[1], 0)) > 0.25:
            # the palm is on the lens side: the hand itself lies over the thing, the fingers go on from it
            F.hand_over(ctx, rig, nm, part=None)
        for i in range(4):
            y_ = yb - h * (0.34 + 0.12 * i)
            sweep = math.pi * (0.66 if i in (0, 3) else 0.76)
            pts = _ring(cam, (cx, cs), rr, y_, a_palm, a_palm - side * sweep, 20)     # round the far side
            runs += _finger(ctx, cam, pts, skin, fw, ink)
        # the thumb round the other way, a little higher
        pts = _ring(cam, (cx, cs), rr, yb - h * 0.76, a_palm, a_palm + side * math.pi * 0.5, 12)      # the near side
        runs += _finger(ctx, cam, pts, skin, fw * 1.05, ink)
    out.update(box=info['box'], fingers=runs, palm=cam.p2(P), axis=(cx, cs, yb), r=r, h=h, palm3=P, side=side)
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

    def report(self):
        """the physical-sense problems of this desk shot (empty when sound)"""
        return list(self.problems)


def _rig_box(rig, names):
    pts = [rig.proj(rig.J[n])[:2] for n in names if n in rig.J]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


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
        joints['armR'] = dict(flex=38, abd=14, elbow=96, twist=-10, pron=0) if kind != 'phone' else dict(flex=26, abd=8, elbow=104, twist=22)
        joints['handR'] = 'grip'
        if kind == 'phone':
            joints['nod'] = 14           # looking down at it
    if head_turn:
        joints['turn'] = head_turn
    pose_d = F.named(pose, st, yaw=yaw)
    for kk, v in joints.items():
        pose_d[kk] = {**pose_d[kk], **v} if isinstance(v, dict) and isinstance(pose_d.get(kk), dict) else v
    pose_d['pitch'] = pitch
    # draw the person off-screen first to get the rig (the layers below draw it again, part by part)
    probe = cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4)
    keep, C.FOCUS = C.FOCUS, None
    rig = F.person(cairo.Context(probe), x, y, height, st, pose_d, yaw=yaw, expr=exprs, t=t, seed=seed, palette=palette)
    C.FOCUS = keep
    R.rig = rig
    face = F.EXPR[exprs]

    front = cam.st >= 0                    # the lens sees the person's front (the desk is between them and us)

    def legs(ctx):
        F.draw(ctx, rig, face, only={1})

    def body(ctx):
        # from behind, the legs go under the desk top before it is drawn (legs())
        # from behind, the legs go under the desk top before it is drawn (legs()), and the forearms stay in the
        # figure's own depth sort (a hand reaching forward goes behind the head); from the front the forearms come
        # after the desk top they lie on (arms())
        F.draw(ctx, rig, face, only={1, 1.9, 2, 3, 4} if front else {1.9, 2, 3, 4, 5})

    def arms(ctx):
        if front:
            F.draw(ctx, rig, face, only={5})
    front = cam.st >= 0                    # the lens sees the person's front (the desk is between them and us)
    body_d = cam.depth((0, 0, -1.0))
    hand_d = max(cam.depth(rig.J['handR']), cam.depth(rig.J['handL']))
    before, after = [], []

    R.depth = {'body': body_d}

    def put(name, d, fn):
        R.depth[name] = d
        (after if d is not None and d >= body_d else before).append((d if d is not None else body_d, name, fn))
    # the chair's base is judged against the feet and its back against the hips, the parts they can hide or be
    # hidden by (a base behind the feet drawn over them shows the feet "behind the chair")
    J = rig.J
    lvl = lambda f_, s_: cam.depth((f_, s_, -1.0))
    ref = {'base': sum(lvl(J[n][0], J[n][1]) for n in ('toeR', 'toeL', 'heelR', 'heelL')) / 4,
           'back': lvl(J['hipR'][0] * 0.5 + J['hipL'][0] * 0.5, 0.0)}
    for name, d, fn in _chair_parts(cam, L, s.col(chair_col)):
        if name == 'seat':
            before.append((-1e9, name, fn))
        else:
            R.depth['chair-' + name] = d
            (after if d >= ref.get(name, body_d) else before).append((d, 'chair-' + name, fn))
    dparts = _desk_parts(cam, L, wood)
    for name, d, fn in dparts:
        if name == 'top':
            (after if front else before).append(((1e8 if front else 1e8 * -1) * 0 + (body_d + 1e-3 if front else body_d - 1e-3), 'desk-top', fn))
        else:
            put('desk-' + name, d, fn)
    on_desk = []
    res = {}
    D = L['desk']
    if device == 'monitor':
        K = L['keyboard']
        on_desk.append((cam.depth((K['f'], 0, D['top'])), 'keyboard', lambda ctx: _keyboard(ctx, cam, K, D['top'], C.mixc(dcol, s.paper, 0.25)), True))
        mparts, res = _monitor_parts(cam, L, dcol, screen, t or 0.0, on)
        for name, d, fn in mparts:
            on_desk.append((d, name, fn, False))
    else:
        lparts, res = _laptop_parts(cam, L, _tone('metal') if device_col is None else dcol, screen, on)
        for name, d, fn in lparts:
            on_desk.append((d, name, fn, name == 'laptop'))
    for it, q in L['items'].items():
        if holding is not None and holding[0] == it:
            continue
        on_desk.append((cam.depth((q['f'], q['s'], q['y'])), it,
                        lambda ctx, it=it, q=q: thing(ctx, cam, it, q['f'], q['s'], q['y'], st['build']['hand'], t=t or 0.0), False))
    # the forearms and hands lie over the keyboard (and the laptop's base) whatever the depth
    under_hands = max([d for d, n, f_, u in on_desk if u] + [-1e9])
    arms_d = max(hand_d, under_hands + 1e-4)
    on_desk.append((arms_d, 'arms', arms, False))
    late_held = None
    if holding is not None:
        hk = holding
        if held_behind(rig):     # seen behind the body: drawn just before it, the head and body cover it
            late_held = lambda ctx: R.parts.append(('held', hold(ctx, rig, hk[0], 'R', how=hk[1], t=t or 0.0, fingers=False)))
        else:
            on_desk.append((arms_d + 1e-4, 'held-' + hk[0],
                            lambda ctx: R.parts.append(('held', hold(ctx, rig, hk[0], 'R', how=hk[1], t=t or 0.0))), False))
    for d, name, fn, _u in on_desk:
        # from the front everything on the desk comes after the desk top, which comes after the body
        target = after if (front or d >= body_d or name == 'arms' or name.startswith('held')) else before
        # from behind, what is on the desk is behind the person; from the front, in front: and always over the top
        target.append(((body_d + 2e-3 + d * 1e-6 + (d - body_d) if target is after else d), name, fn))
    before.sort(key=lambda e: e[0])
    after.sort(key=lambda e: e[0])
    # keep the desk top first among what comes after the body, and before anything that stands on it
    if front:
        after.sort(key=lambda e: (e[1] != 'desk-top' and not e[1].startswith('desk-') and not e[1].startswith('chair-'), e[0]))
    else:
        top = [e for e in before if e[1] == 'desk-top']
        rest = [e for e in before if e[1] != 'desk-top']
        low = [e for e in rest if e[1].startswith('desk-') or e[1].startswith('chair') or e[1] == 'seat']
        high = [e for e in rest if e not in low]
        before = sorted(low, key=lambda e: e[0]) + [(0, 'legs', legs)] + top + sorted(high, key=lambda e: e[0])
    C.soft_shadow(ctx, x + (L['desk']['near'] + L['desk']['far']) / 2 * cam.ct * k, y + 0.3 * k * cam.sp,
                  D['half'] * k * 1.05, max(4, D['half'] * k * 0.12 + 0.6 * k * cam.sp), 0.18)
    for _, name, fn in before:
        fn(ctx); R.order.append(name)
    if late_held:
        late_held(ctx); R.order.append('held-behind')
    body(ctx); R.order.append('body')
    for _, name, fn in after:
        fn(ctx); R.order.append(name)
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
        if cosang < math.cos(math.radians(CHEAT_MAX + 1)):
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
    E, W = J['elbowR'], J['wristR']
    if not (min(E[2], W[2]) - B['wWrist'] * 1.5 <= D['top'] <= max(E[2], W[2]) + B['wWrist'] * 1.5):
        bad.append('desk: its top is not under the forearms')
    Ch = L['chair']
    if not Ch['f0'] <= J['hipR'][0] <= Ch['f1']:
        bad.append('chair: the hips are off the seat')
    for nm in 'RL':
        if abs(J['heel' + nm][2]) > 0.06:
            bad.append(f'foot {nm}: {J["heel" + nm][2]:.2f} hu off the floor')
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
    if 'desk-top' in o:
        i = o.index('desk-top')
        for thing_ in ('keyboard', 'laptop', 'mug', 'phone', 'can', 'bottle', 'stand'):
            if thing_ in o and o.index(thing_) < i:
                bad.append(f'order: {thing_} drawn before the desk top it stands on')
    # furniture against the body part it can hide or be hidden by, from the geometry alone (not from the numbers
    # that chose the order): the chair's base against the feet, its back against the hips (owner, 11 Dec: "I can see
    # the feet of the character behind the chair")
    lvl = lambda f, s_: cam.depth((f, s_, -1.0))
    Ch = L['chair']
    feet = sum(lvl(J[n][0], J[n][1]) for n in ('toeR', 'toeL', 'heelR', 'heelL')) / 4
    hips = lvl(J['hipR'][0] * 0.5 + J['hipL'][0] * 0.5, 0.0)
    cf = (Ch['f0'] + Ch['f1']) / 2
    tests = [('chair-base', lvl(cf, 0.0), feet, 'legs' if 'legs' in o else 'body', 'the feet'),
             ('chair-back', lvl(Ch['f0'], 0.0), hips, 'body', 'the back')]
    for name, d, ref, who, what in tests:
        if name not in o or who not in o:
            continue
        i, j = o.index(name), o.index(who)
        if d > ref + 0.05 and i < j:
            bad.append(f'order: {name} is nearer the lens than {what} but drawn under them')
        if d < ref - 0.05 and i > j:
            bad.append(f'order: {name} is behind {what} but drawn over them')
    if 'arms' in o:
        for u in ('keyboard', 'laptop'):
            if u in o and o.index(u) > o.index('arms'):
                bad.append(f'order: {u} drawn over the hands that type on it')
    if 'stand' in o and 'monitor' in o and screen_seen(cam, 'monitor', L) > 0 and o.index('stand') > o.index('monitor'):
        bad.append('order: the monitor stand drawn over the screen')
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


def check_all(builds=('pop', 'pop-sam', 'pop-iris', 'chunky', 'cute'), devices=('monitor', 'laptop'),
              holds=(None, ('mug', 'body'), ('mug', 'handle'), ('can', None), ('phone', None))):
    """every build x view x device x hold drawn off-screen and checked; returns the problems"""
    from . import style
    import os
    if not getattr(look, '_loaded_for_check', False):
        style.load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'examples', 'blank', 'brand.json'))
    bad = []
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 600, 600)
    for b in builds:
        for dv in devices:
            for v in VIEWS:
                for hk in holds:
                    ctx = cairo.Context(surf)
                    R = draw(ctx, 300, 560, 420, build=b, view=v, device=dv, holding=hk, items=('mug', 'phone'))
                    bad += [f'{b} {dv} {v} {hk and hk[0]}: {p}' for p in R.problems]
                    if hk:
                        held = [p[1] for p in R.parts if p[0] == 'held']
                        bad += [f'{b} {dv} {v} {hk[0]}: {p}' for p in grip_problems(R.rig, held[0] if held else None, hk)]
    # the checks must still catch the desk film's mistakes: a screen turned to the camera, a mug off the palm
    ctx = cairo.Context(surf)
    R = draw(ctx, 300, 560, 420, view='three-quarter', cheat=170)
    if not any(p.startswith('screen: turned') for p in R.problems):
        bad.append('self-test: a monitor that faces the camera, not the person, was not caught')
    R = draw(ctx, 300, 560, 420, view='over-shoulder')
    R.order = [n for n in R.order if n != 'chair-base']
    R.order.insert(0, 'chair-base')
    if not any('chair-base' in p for p in check(R)):
        bad.append('self-test: a chair base drawn under the feet it stands in front of was not caught')
    R = draw(ctx, 300, 560, 420, view='three-quarter', holding=('mug', 'body'))
    out = dict(R.parts[0][1]) if R.parts else {}
    if out:
        out['axis'] = (out['axis'][0], out['palm3'][1] + 0.3 * out['side'], out['axis'][2])
        if not any('outside of the hand' in p for p in grip_problems(R.rig, out, ('mug', 'body'))):
            bad.append('self-test: a mug held on the outside of the hand was not caught')
    held = dict(box=(R.rig.p['x'] + 400, 0, 40, 40), palm=R.rig.screen('handR'), fingers=[])
    if not grip_problems(R.rig, held, ('mug', 'body')):
        bad.append('self-test: a mug far from the palm was not caught')
    return bad


def grip_problems(rig, held, how):
    """a held thing: it must be drawn, its middle within a palm's reach of the palm, and the visible fingers must
    touch its outline (start or end within a finger's width of it) unless the lens sees only the back of the hand"""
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
    fw = rig.st['build']['hand'] * 0.17 * rig.k
    for run in held['fingers']:
        inside = [x - fw * 1.5 <= p[0] <= x + w + fw * 1.5 and y - fw * 1.5 <= p[1] <= y + h + fw * 1.5 for p in run]
        if not all(inside):
            bad.append('held: a finger leaves the thing it holds')
            break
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


def grips_sheet(path, brand=None, build='pop-sam', yaws=(90, 50, 15, -20, -60, -100, 150), cell=520):
    """every held thing (rows) at every angle (columns), standing, at full size: the fingers must come round the
    outline from outside and never stop inside it"""
    _sheet_style(brand)
    st = _st(build)
    kinds = [('mug', 'body'), ('mug', 'handle'), ('can', None), ('bottle', None), ('phone', None)]
    W_, H_ = cell * len(yaws), (cell + 40) * len(kinds)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W_, H_)
    ctx = cairo.Context(surf)
    s = look.S()
    C.rect(ctx, 0, 0, W_, H_, s.col('paper'))
    for j, (kind, how) in enumerate(kinds):
        for i, yw in enumerate(yaws):
            x0, y0 = i * cell, j * (cell + 40)
            ctx.save(); ctx.rectangle(x0, y0, cell, cell); ctx.clip()
            C.rect(ctx, x0, y0, cell, cell, _tone('wall'))
            height = cell * 1.45
            p = F.named('stand', st, yaw=yw)
            if kind == 'phone':
                p['armR'] = dict(flex=34, abd=10, elbow=112, twist=10)
            else:
                p['armR'] = dict(flex=36, abd=14, elbow=92, twist=-10, pron=0)
            p['handR'] = 'grip'
            p['pitch'] = 10
            # frame the hand: put the person so the right hand lands in the middle of the cell
            probe = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4))
            r0 = F.person(probe, 0, 0, height, st, p, yaw=yw, expr='happy')
            hx, hy = r0.screen('handR')
            px, py = x0 + cell * 0.5 - hx, y0 + cell * 0.6 - hy
            if held_behind(r0):
                rig = F.person(probe, px, py, height, st, p, yaw=yw, expr='happy')
                out = hold(ctx, rig, kind, 'R', how=how, fingers=False)
                F.person(ctx, px, py, height, st, p, yaw=yw, expr='happy')
            else:
                rig = F.person(ctx, px, py, height, st, p, yaw=yw, expr='happy')
                out = hold(ctx, rig, kind, 'R', how=how)
            probs = grip_problems(rig, out, (kind, how))
            ctx.restore()
            _label(ctx, x0 + 10, y0 + cell + 26, f'{kind}{" by " + how if how else ""} · yaw {yw}  ' + ('OK' if not probs else probs[0]),
                   18, (0.1, 0.45, 0.2, 1) if not probs else (0.75, 0.1, 0.1, 1))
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
