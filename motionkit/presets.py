"""Presets: any mascot from a short spec. Every body part has named presets; `build(spec, palette)` puts them
together as a `character.Character` (one skin, a body that bends, the standard eyes, mouth and hands), so the same
acting, lip sync, head turn and clothes work on all of them.

    spec = dict(name='Lulu', colors=dict(skin='lulu_skin', hair='lulu_hair', cloth='lulu_cloth', cloth2='lulu_cloth2'),
                head='round', ears='side', muzzle='none', hair='puffs', body='bean', legs=46, feet='shoe',
                clothes=('dress',), accessories=('glasses',))
    lulu = presets.build(spec, palette)
    lulu.actor(pose_fn).draw(cv, t, x, y)

HEADS, BODIES, EARS, MUZZLES, HAIR, FEET, CLOTHES, ACCESSORIES list the presets. A spec is what an AI writes from a
one-line brief; anything the presets do not have (a prop, a special tail, a logo) is added to `character.art` by
hand afterwards with `drawn.pen`, as in `examples/mascot-lab/capi.py`. Colours are names in the film's palette;
shade and light tones are made from them.

    python -m motionkit.presets        # self-test: every preset builds and passes the audit
"""
import math

from . import character
from .character import Character, eye, hand, mouth, shade
from .drawn import Art, oval, pen, squircle

HEADS = ('round', 'slab', 'trapezoid', 'wedge', 'pear', 'egg')
BODIES = ('wedge', 'pear', 'box', 'bean', 'tee')
EARS = ('round', 'pointed', 'long', 'floppy', 'side', 'bump', 'big', 'none')
MUZZLES = ('slab', 'round', 'pointed', 'wide', 'long', 'disc', 'beak', 'bill', 'hook', 'trunk', 'none')
BEAKS = ('beak', 'bill', 'hook')
HAIR = ('none', 'tuft', 'bob', 'puffs', 'spiky', 'fringe', 'long', 'curly', 'bun')
FULL_HAIR = ('bob', 'puffs', 'spiky', 'fringe', 'long', 'curly', 'bun')
FEET = ('paw', 'shoe', 'boot', 'none', 'talon', 'dangle')
TAILS = ('none', 'stub', 'long', 'fluffy', 'thick', 'coil', 'sting', 'feathers')
CLOTHES = ('tee', 'overalls', 'dress', 'scarf', 'vest', 'bow', 'shell', 'elytra')
ACCESSORIES = ('glasses', 'cap', 'beanie', 'crown', 'flower', 'antlers', 'horns', 'antennae')
MASKS = ('none', 'eyes', 'face')
TEETH = (None, 'row', 'buck', 'tusks')
MARKS = ('none', 'spots', 'stripes', 'rings')
BACKS = ('none', 'wings', 'beewings', 'house')
REARS = ('none', 'slug', 'segments', 'snake', 'abdomen', 'haunch')   # a long body behind the chest: another body plan
NOSES = ('slab', 'button', 'human', 'dots', 'horn', 'none')
VEHICLES = ('car', 'truck', 'bus')

DEFAULT = dict(
    name='mascot', scale=1.0, head='slab', head_w=330, head_h=260, eyes='squircle', eye=38, eye_tall=1.18, eye_gap=132,
    eye_y=-0.12, uneven=1.16, iris=None, brows='slab', ears='round', muzzle='slab', snout=1.0, nose='slab', teeth=None, whiskers=True,
    freckles=False, hair='none', body='wedge', body_w=250, body_h=236, belly=True, chest=True, arm=112, arm_w=22,
    hands='mitten', legs=0, feet='paw', tail='none', clothes=(), accessories=(), cheeks=True, kind=None, fur=True,
    body_depth=0.8, head_depth=0.9, neck=0, neck_w=None, mask='none',
    marks='none', lashes=False, back='none', arms=True, rear='none', rear_len=1.7, yaw=0.0)


def tone(pal, c, k):
    """a colour of the palette made darker (k < 0) or lighter (k > 0): an (r, g, b) tuple"""
    r, g, b = (pal[c] if isinstance(c, str) else c)[:3]
    if k < 0:
        return (r * (1 + k), g * (1 + k) * (1 + k * 0.12), b * (1 + k) * (1 + k * 0.05))
    return (r + (1 - r) * k, g + (1 - g) * k, b + (1 - b) * k)


def head_verts(shape, a, b):
    """a head outline as pen vertices round (0, 0), half-width a, half-height b"""
    r = min(a, b)
    return {
        'round': [(-a, -b), (a, -b), (a, b), (-a, b)],
        'slab': [(-a * 0.96, -b, r * 0.62), (a * 0.94, -b, r * 0.7), (a, b, r * 0.56), (-a, b, r * 0.6)],
        'trapezoid': [(-a * 0.76, -b, r * 0.6), (a * 0.76, -b, r * 0.6), (a, b, r * 0.66), (-a, b, r * 0.66)],
        'wedge': [(-a, -b, r * 0.62), (a, -b, r * 0.62), (a * 0.74, b, r * 0.7), (-a * 0.74, b, r * 0.7)],
        'pear': [(-a * 0.66, -b, None), (a * 0.66, -b, None), (a, b * 0.3, None), (a * 0.78, b, r * 0.5), (-a * 0.78, b, r * 0.5),
                 (-a, b * 0.3, None)],
        'egg': [(-a * 0.8, -b), (a * 0.8, -b), (a, b), (-a, b)],
    }[shape]


def body_verts(shape, w, yb, yt, grow=0.0):
    """a body outline as pen vertices: half-width w at the widest, from the bottom yb up to yt"""
    w = w + grow
    t, b_, rt, rb = {'wedge': (0.76, 1.0, 0.56, 0.46), 'pear': (0.6, 1.0, 0.5, 0.6), 'box': (0.92, 0.96, 0.36, 0.36),
                     'bean': (0.84, 0.92, None, None), 'tee': (1.0, 0.8, 0.4, 0.44)}[shape]
    return [(-w * b_, yb, None if rb is None else w * rb), (w * b_, yb, None if rb is None else w * rb),
            (w * t, yt - grow, None if rt is None else w * rt), (-w * t, yt - grow, None if rt is None else w * rt)]


def build(spec, pal):
    """a Character from a spec (see DEFAULT for every field) and a palette {name: (r, g, b)}"""
    S = dict(DEFAULT, **spec)
    C = dict(skin='paper', skin2=None, hair=None, cloth='accent', cloth2=None, accent='accent', shoe=None, nose='ink',
             ear_in=None, cheek=None, line='ink', ear=None, limb=None, mask=None, horn=None, mark=None, wing=None)
    C.update(S.get('colors', {}))
    k = S['scale']
    SK = C['skin']
    EAR, LIMB = C['ear'] or SK, C['limb'] or SK
    HORN = C['horn'] or tone(pal, 'paper', -0.14)
    SKs, SKl = tone(pal, SK, -0.13), tone(pal, SK, 0.22)
    SK2 = C['skin2'] or tone(pal, SK, 0.42)
    SK2s = tone(pal, SK2, -0.1)
    HR = C['hair'] or SK
    HRs, HRl = tone(pal, HR, -0.16), tone(pal, HR, 0.2)
    CL, CL2 = C['cloth'], C['cloth2'] or tone(pal, C['cloth'], -0.3)
    CLs, CL2s = tone(pal, CL, -0.14), tone(pal, CL2, -0.14)
    SH = C['shoe'] or tone(pal, SK, -0.45)
    EIN = C['ear_in'] or tone(pal, SK, -0.3)
    CHK = C['cheek'] or (1.0, 0.52, 0.48)
    NOSE, LINE, ACC = C['nose'], C['line'], C['accent']
    clothes, acc = tuple(S['clothes']), tuple(S['accessories'])
    mz_ = S['muzzle']
    human = (S['kind'] or ('human' if S['muzzle'] == 'none' else 'animal')) == 'human'
    fur = S['fur'] and not human

    Lg = S['legs'] * k
    bw, bh = S['body_w'] * k / 2, S['body_h'] * k
    yb = -(10 * k + Lg)
    yt = yb - bh
    a, b = S['head_w'] * k / 2, S['head_h'] * k / 2
    NK = S['neck'] * k                                            # a neck lifts the head off the body
    hy = yt + 22 * k - b - NK                                    # the head's middle: it sits a little into the body (or the neck)
    A = Art()
    A.part('root')
    A.part('shadow', 'root')
    A.part('foot_l', 'root', pivot=(-bw * 0.46, yb + 4 * k))
    A.part('foot_r', 'root', pivot=(bw * 0.46, yb + 4 * k))
    A.part('body', 'root', pivot=(0, yb + 10 * k))
    A.bend('body', (0, yb + 10 * k), (0, yt + 8 * k))
    A.part('tail', 'body', pivot=(bw * 0.7, yb - bh * 0.2))
    A.part('wing_l', 'body', pivot=(-bw * 0.3, yt + bh * 0.4))
    A.part('wing_r', 'body', pivot=(bw * 0.3, yt + bh * 0.4))
    A.part('house', 'root' if S['rear'] != 'none' else 'body', pivot=(bw * 0.4, yb - bh * 0.4))
    A.part('rear', 'root', pivot=(0, yb - bh * 0.3))               # the body behind lies on the ground: it does not lean with the chest
    A.part('neck', 'body', pivot=(0, yt + 12 * k))
    A.part('neck_tail', 'neck', pivot=(-bw * 0.42, yt + 26 * k))
    A.part('head', 'body', pivot=(0, yt + 10 * k - NK))
    A.part('ear_l', 'head', pivot=(-a * 0.72, hy - b * 0.8))
    A.part('ear_r', 'head', pivot=(a * 0.72, hy - b * 0.8))
    A.part('hair', 'head', pivot=(0, hy - b))
    A.part('puff_l', 'head', pivot=(-a * 0.9, hy - b * 0.55))
    A.part('puff_r', 'head', pivot=(a * 0.9, hy - b * 0.55))
    A.part('hat', 'head', pivot=(0, hy - b * 0.86))
    A.part('pom', 'hat', pivot=(0, hy - b * 1.5))
    A.part('cheeks', 'head', pivot=(0, hy + b * 0.3))
    A.part('muzzle', 'head', pivot=(0, hy + b * 0.42))
    A.part('trunk', 'muzzle', pivot=(0, hy + b * 0.2))
    A.part('nosep', 'muzzle', pivot=(0, hy + b * 0.42))
    A.part('nosetip', 'head', pivot=(0, hy + b * 0.1 + 16 * k))
    A.surface('torso', 0.0, bw, depth=S['body_depth'])
    A.surface('skull', 0.0, a, depth=S['head_depth'], key='head_yaw')
    A.on('body', 'torso', 'front')
    A.on('foot_l', 'torso', 'attach')
    A.on('foot_r', 'torso', 'attach')
    A.on('tail', 'torso', 'attach', phi=125, scale='mirror')
    A.on('wing_l', 'torso', 'attach', phi=-120, scale='thin', thin=0.5)     # wings and a snail's house are on the BACK
    A.on('wing_r', 'torso', 'attach', phi=120, scale='thin', thin=0.5)
    A.on('rear', 'torso', 'attach', phi=180, scale='trail', out=0.0)   # the long body lies behind the chest
    if S['rear'] != 'none':                                        # ... and the house rides on it
        A.on('house', 'torso', 'attach', phi=180, scale='rigid', out=S['rear_len'] * 1.0, at=0.0)
    else:
        A.on('house', 'torso', 'attach', phi=140, scale='rigid', out=1.3)
    A.on('head', 'skull', 'front')
    for n_, sg_ in (('ear_l', -1), ('ear_r', 1)):
        if S['ears'] == 'bump':                                    # eye mounds sit where the eyes are and turn with them
            A.on(n_, 'skull', 'attach', at=sg_ * S['eye_gap'] * k / 2, scale='thin', thin=0.7, vis='front')
        else:
            A.on(n_, 'skull', 'attach', scale='thin', thin=0.6, phi=68 * sg_, out=0.72 / 0.927)
    A.on('hair', 'skull', 'front')
    A.on('puff_l', 'skull', 'attach')
    A.on('puff_r', 'skull', 'attach')
    A.on('hat', 'skull', 'outline')
    if S['muzzle'] != 'none':                                      # a snout stands out of the head in profile
        r_, dp_ = dict(slab=(0.72, 0.42), round=(0.46, 0.55), pointed=(0.5, 0.8), wide=(0.86, 0.46), long=(0.8, 0.8), disc=(0.4, 0.42),
                       beak=(0.3, 0.85), bill=(0.44, 0.75), hook=(0.3, 0.8), trunk=(0.5, 0.4)).get(S['muzzle'], (0.6, 0.4))
        dp_ *= S['snout']                                           # how far THIS animal's snout stands out
        A.on('muzzle', 'skull', 'attach', phi=0, scale='round', r=a * r_, deep=dp_, forms=('muzzle',), vis='side')
        A.on('trunk', 'skull', 'attach', phi=0, scale='round', r=a * r_, deep=dp_, sub='tip', tipk=0.3, vis='side', at=0.0)
        A.on('nosep', 'skull', 'attach', phi=0, scale='round', r=a * r_, deep=dp_, sub='tip', vis='side', at=0.0)
    else:                                                          # no snout: the lips are a low form of their own, so a mouth shows in profile
        A.on('muzzle', 'skull', 'attach', phi=0, scale='round', r=a * 0.4, deep=0.22, out=0.84, vis='side')
        A.on('nosep', 'skull', 'attach', phi=0, scale='round', r=a * 0.22, deep=0.5, out=0.86, sub='tip', vis='side', at=0.0)
    A.on('nosetip', 'skull', 'attach', phi=0, vis='side')         # a person's nose shows in profile only
    trail, face = [], {'eye_l': 0.3, 'eye_r': 0.3, 'brow_l': 0.32, 'brow_r': 0.32, 'muzzle': 0.42, 'cheeks': 0.3,
                       'ear_l': -0.1, 'ear_r': -0.1, 'hair': 0.05, 'hat': 0.03, 'puff_l': -0.12, 'puff_r': -0.12}

    def T(vs, dx=0.0, dy=0.0, closed=True):
        return pen([(v[0] + dx, v[1] + dy) + tuple(v[2:]) for v in vs], closed=closed)

    A.add('shadow', oval(0, 2 * k, bw * 1.25, 14 * k), 'shadow', a=0.16)

    # ---- behind everything: hair at the back, a tail
    hair = S['hair']
    if hair in FULL_HAIR and HR != SK:
        A.skin(HR, 10 * k, group='hair')
    if hair == 'bob':
        A.add('hair', T([(-a * 1.12, -b * 1.1, a * 0.8), (a * 1.12, -b * 1.1, a * 0.8), (a * 1.2, b * 1.02, a * 0.3), (-a * 1.2, b * 1.02, a * 0.3)],
                        0, hy), HR, skin='only', group='hair')
    if hair == 'spiky':
        for i in range(5):
            x = (-0.72 + i * 0.36) * a
            A.add('hair', T([(x - a * 0.22, -b * 0.8, 0), (x + (i - 2) * a * 0.07, -b * (1.34 + 0.12 * (i % 2)), 9 * k), (x + a * 0.22, -b * 0.8, 0)], 0, hy),
                  HR, skin='only', group='hair')
    if hair == 'long':
        A.add('hair', T([(-a * 1.1, -b * 1.1, a * 0.8), (a * 1.1, -b * 1.1, a * 0.8), (a * 1.16, b * 1.5, a * 0.3), (a * 0.7, b * 1.62, a * 0.2),
                         (-a * 0.7, b * 1.62, a * 0.2), (-a * 1.16, b * 1.5, a * 0.3)], 0, hy), HR, skin='only', group='hair')
    if hair == 'curly':
        for i in range(9):
            an = math.radians(-200 + i * 27.5)
            A.add('hair', squircle(a * 1.02 * math.cos(an), hy - b * 0.2 + b * 1.0 * math.sin(an), a * (0.3 + 0.04 * (i % 2)), a * 0.3), HR, skin='only', group='hair')
    if hair == 'bun':
        A.add('hair', squircle(0, hy - b * 1.3, a * 0.36, a * 0.32), HR, skin='only', group='hair')
    if hair in ('fringe', 'puffs', 'curly', 'bun'):
        A.add('hair', T([(-a * 1.02, -b * 1.08, a * 0.7), (a * 1.02, -b * 1.08, a * 0.7), (a * 1.05, -b * 0.1, a * 0.2), (-a * 1.05, -b * 0.1, a * 0.2)],
                        0, hy), HR, skin='only', group='hair')
    if hair == 'puffs':
        for sg, nm in ((-1, 'puff_l'), (1, 'puff_r')):
            cx, cy = sg * a * 1.08, hy - b * 0.78
            A.add(nm, squircle(cx, cy, a * 0.42, a * 0.4), HR, skin='only', group='hair')
            trail.append((nm, 0.8, 4.0 + 0.4 * sg))
    tail = S['tail']
    if S['rear'] in ('haunch', 'abdomen'):
        pass                                                       # the tail is drawn at the end of the body behind
    elif tail == 'stub':
        A.add('tail', squircle(bw * 0.86, yb - bh * 0.2, 26 * k, 24 * k), SK, skin='free')
    elif tail == 'long':
        A.add('tail', T([(bw * 0.5, yb - bh * 0.12, 8 * k), (bw * 1.5, yb - bh * 0.3, 14 * k), (bw * 1.62, yb - bh * 0.86, 14 * k),
                         (bw * 1.36, yb - bh * 0.9, 12 * k), (bw * 1.3, yb - bh * 0.42, 10 * k), (bw * 0.5, yb - bh * 0.3, 8 * k)]), SK, skin='free')
        trail.append(('tail', 0.9, 2.2))
    elif tail == 'thick':
        A.add('tail', T([(bw * 0.3, yb - bh * 0.36, 10 * k), (bw * 1.0, yb - bh * 0.2, 30 * k), (bw * 1.9, yb - 16 * k, 8 * k), (bw * 1.86, yb + 4 * k, 6 * k),
                         (bw * 0.3, yb + 4 * k, 10 * k)]), SK, skin='free')
        trail.append(('tail', 0.5, 1.8))
    elif tail == 'fluffy':
        A.add('tail', T([(bw * 0.4, yb - bh * 0.1, 10 * k), (bw * 1.5, yb - bh * 0.16, 40 * k), (bw * 1.76, yb - bh * 0.92, 44 * k),
                         (bw * 1.0, yb - bh * 0.74, 30 * k)]), SK, skin='free')
        A.add('tail', T([(bw * 1.3, yb - bh * 0.62, 20 * k), (bw * 1.72, yb - bh * 0.7, 22 * k), (bw * 1.7, yb - bh * 0.96, 22 * k),
                         (bw * 1.28, yb - bh * 0.9, 20 * k)]), SK2)
        trail.append(('tail', 1.0, 2.0))

    elif tail == 'coil':                                           # a snake: the body rises out of its own coil
        A.add('root', T([(-bw * 1.5, yb - bh * 0.26, 34 * k), (bw * 1.5, yb - bh * 0.26, 34 * k), (bw * 1.66, yb + 12 * k, 30 * k),
                         (-bw * 1.66, yb + 12 * k, 30 * k)]), SK, skin='free')
        A.add('root', T([(-bw * 1.16, yb - bh * 0.46, 30 * k), (bw * 1.16, yb - bh * 0.46, 30 * k), (bw * 1.3, yb - bh * 0.16, 30 * k),
                         (-bw * 1.3, yb - bh * 0.16, 30 * k)]), SK, skin='free')
        A.add('tail', T([(bw * 0.9, yb - bh * 0.2, 10 * k), (bw * 2.3, yb - bh * 0.3, 6 * k), (bw * 2.36, yb - bh * 0.22, 4 * k), (bw * 0.9, yb + 2 * k, 10 * k)]),
              SK, skin='free')
        trail.append(('tail', 0.6, 2.4))
    elif tail == 'feathers':                                       # a bird: three tail feathers fanned out behind
        for i, an_ in enumerate((-16, 6, 28)):
            A.add('tail', pen([(bw * 0.4, yb - bh * 0.22, 6 * k), (bw * (1.3 + 0.1 * (i == 1)), yb - bh * (0.34 - 0.14 * i), 16 * k),
                               (bw * (1.3 + 0.1 * (i == 1)), yb - bh * (0.2 - 0.14 * i), 16 * k), (bw * 0.4, yb - bh * 0.06, 6 * k)]), tone(pal, SK, -0.1 - 0.06 * i))
        trail.append(('tail', 0.7, 2.6))
    elif tail == 'sting':
        A.add('tail', T([(bw * 0.5, yb - bh * 0.36, 0), (bw * 1.3, yb - bh * 0.16, 3 * k), (bw * 0.5, yb - bh * 0.04, 0)]), LINE)
    WG = C['wing'] or CL
    RL = S['rear_len'] * bw * 2                                    # how long the body behind is
    rear = S['rear']
    MKr = C['mark'] or tone(pal, SK, -0.2)
    _late = []
    late = lambda *a_, **kw_: _late.append((a_, kw_))          # details of the body behind: painted after the skin
    if rear == 'slug':                                             # one long foot on the ground, tapering to a tip
        A.add('rear', pen([(-bw * 0.3, yb - bh * 0.84, 20 * k), (RL * 0.5, yb - bh * 0.74, bh * 0.5), (RL * 1.0, yb - bh * 0.14, bh * 0.12), (RL * 1.06, yb + 12 * k, 4 * k),
                           (-bw * 0.3, yb + 12 * k, 10 * k)]), SK, skin='free', name='rearshape')
        late('rear', pen([(-bw, yb - 16 * k, 0), (RL * 1.1, yb - 10 * k, 0), (RL * 1.1, yb + 20 * k, 0), (-bw, yb + 20 * k, 0)]), SK2, clip='rearshape', a=0.9)
        for i in range(7):
            late('rear', oval(RL * (0.08 + 0.13 * i), yb - 4 * k, RL * 0.05, 5 * k), SK2s, clip='rearshape', a=0.7)
        for i in range(5):
            late('rear', oval(RL * (0.16 + 0.17 * i), yb - bh * (0.42 - 0.05 * i), (11 - i) * k, (9 - i) * k, -10), MKr, clip='rearshape', a=0.5)
        late('rear', pen([(RL * 0.05, yb - bh * 0.6, 0), (RL * 0.4, yb - bh * 0.58, None), (RL * 0.8, yb - bh * 0.3, 0)], closed=False), SKl, stroke=6 * k, clip='rearshape', a=0.4)
        late('rear', pen([(-bw, yb - bh * 0.2, 0), (RL * 1.1, yb - bh * 0.14, 0), (RL * 1.1, yb - 14 * k, 0), (-bw, yb - 18 * k, 0)]), SKs, clip='rearshape', a=0.3)
    elif rear == 'segments':                                       # a caterpillar: round segments, each with a foot
        n_ = 5
        for i in range(n_):
            r_ = bh * (0.36 - 0.035 * i)
            x_ = RL * (0.12 + 0.2 * i)
            A.add('rear', squircle(x_, yb - r_ + 6 * k, r_ * 1.05, r_), SK, skin='free', name='seg%d' % i)
            late('rear', pen([(x_ - r_ * 0.2, yb - r_ * 2.2, 0), (x_ + r_ * 0.3, yb - r_ * 2.2, 0), (x_ + r_ * 0.3, yb + 20 * k, 0), (x_ - r_ * 0.2, yb + 20 * k, 0)]), MKr,
                  clip='seg%d' % i, a=0.85)
            late('rear', oval(x_ - r_ * 0.3, yb - r_ * 1.5, r_ * 0.34, r_ * 0.16, -20), 'paper', clip='seg%d' % i, a=0.25)
            late('rear', pen([(x_ - r_ * 1.2, yb - r_ * 0.3, 0), (x_ + r_ * 1.2, yb - r_ * 0.3, 0), (x_ + r_ * 1.2, yb + 20 * k, 0), (x_ - r_ * 1.2, yb + 20 * k, 0)]), SKs,
                  clip='seg%d' % i, a=0.4)
            for dx_ in (-0.36, 0.3):
                late('rear', oval(x_ + r_ * dx_, yb + 6 * k, 9 * k, 7 * k), tone(pal, SK, -0.34))
    elif rear == 'snake':                                          # one long body in waves on the ground, thinner to the tail
        n_ = 34
        for i in range(n_):
            u_ = i / (n_ - 1)
            r_ = bh * (0.3 - 0.24 * u_)
            x_ = RL * 1.25 * u_
            y_ = yb - r_ + 6 * k - bh * 0.34 * max(math.sin(u_ * 9.0 + 0.6), 0.0) * (1 - u_ * 0.5)
            A.add('rear', oval(x_, y_, r_ * 1.3, r_), SK, skin='free', name='sn%d' % i)
            if i % 4 == 0:
                late('rear', pen([(x_ - r_ * 0.7, y_ - r_ * 0.5, 0), (x_, y_ - r_ * 1.1, 0), (x_ + r_ * 0.7, y_ - r_ * 0.5, 0), (x_, y_ - r_ * 0.1, 0)]), MKr,
                      clip='sn%d' % i, a=0.75)
            late('rear', pen([(x_ - r_ * 1.3, y_ + r_ * 0.3, 0), (x_ + r_ * 1.3, y_ + r_ * 0.3, 0), (x_ + r_ * 1.3, y_ + r_ * 1.0, 0), (x_ - r_ * 1.3, y_ + r_ * 1.0, 0)]), SK2,
                  clip='sn%d' % i, a=0.8)
    elif rear == 'abdomen':                                        # an insect in the air: the striped abdomen hangs behind and below
        ax_, ay_, al_, ah_ = RL * 0.5, yb - bh * (0.16 if S['feet'] == 'dangle' else 0.62), RL * 0.62, bh * 0.46   # on the ground it is carried higher
        A.add('rear', oval(ax_, ay_, al_, ah_, 16), SK, skin='free', name='rearshape')
        for i in range(3):
            x_ = RL * (0.3 + 0.27 * i)
            late('rear', pen([(x_ - RL * 0.07, ay_ - ah_ * 1.05, 0), (x_ + RL * 0.07, ay_ - ah_ * 1.05, 0), (x_ + RL * 0.1, ay_ + ah_ * 1.05, 0), (x_ - RL * 0.04, ay_ + ah_ * 1.05, 0)]),
                  MKr, clip='rearshape', a=0.92)
        late('rear', oval(ax_ - al_ * 0.3, ay_ - ah_ * 0.5, al_ * 0.4, ah_ * 0.16, 16), 'paper', clip='rearshape', a=0.28)
        late('rear', oval(ax_ + al_ * 0.1, ay_ + ah_ * 0.7, al_ * 0.9, ah_ * 0.36, 16), SKs, clip='rearshape', a=0.4)
        if tail == 'sting':
            late('rear', pen([(RL * 1.02, ay_ + ah_ * 0.1, 0), (RL * 1.3, ay_ + ah_ * 0.62, 3 * k), (RL * 0.98, ay_ + ah_ * 0.56, 0)]), LINE)
    elif rear == 'haunch':                                         # four legs: the barrel of the body and the hind legs behind the chest
        ty_, fw_ = yt + bh * 0.26, bw * 0.36
        A.add('rear', pen([(-bw * 0.4, ty_, bh * 0.2), (RL * 0.86, ty_ - bh * 0.04, bh * 0.4), (RL, yb - bh * 0.1, bh * 0.4), (RL * 0.9, yb + 2 * k, bh * 0.2),
                           (-bw * 0.4, yb + 2 * k, bh * 0.1)]), SK, skin='free', name='rearshape')
        A.add('rear', pen([(RL - fw_ * 3.3, yb - bh * 0.2, 8 * k), (RL - fw_ * 1.7, yb - bh * 0.2, 8 * k), (RL - fw_ * 1.6, 2 * k, 13 * k), (RL - fw_ * 3.5, 2 * k, 14 * k)]),
              tone(pal, SK, -0.2), name='hindfar')                 # the hind leg of the far side, darker, behind the near one
        A.add('rear', pen([(RL - fw_ * 1.9, yb - bh * 0.3, 12 * k), (RL - fw_ * 0.1, yb - bh * 0.3, 12 * k), (RL + fw_ * 0.1, 2 * k, 13 * k), (RL - fw_ * 2.0, 2 * k, 14 * k)]),
              SK, skin='free', name='hindnear')
        for nm_, x_, c_ in (('hindfar', RL - fw_ * 2.55, -0.46), ('hindnear', RL - fw_ * 0.95, -0.3)):
            for i in range(3):
                late('rear', oval(x_ + (i - 1) * fw_ * 0.6, -6 * k, fw_ * 0.3, 10 * k), tone(pal, SK, c_), clip=nm_ if nm_ == 'hindfar' else None)
        late('rear', pen([(-bw, yb - bh * 0.22, 0), (RL * 0.5, yb - bh * 0.3, None), (RL * 1.1, yb - bh * 0.22, 0), (RL * 1.1, yb + 20 * k, 0), (-bw, yb + 20 * k, 0)]),
              SK2, clip='rearshape', a=0.85)
        late('rear', pen([(-bw * 0.2, ty_ + 10 * k, 0), (RL * 0.4, ty_ + 4 * k, None), (RL * 0.8, ty_ + 14 * k, 0)], closed=False), SKl, stroke=7 * k, clip='rearshape', a=0.35)
        late('rear', pen([(RL * 0.6, yb - bh * 0.5, 0), (RL * 0.7, yb - bh * 0.26, None), (RL * 0.94, yb - bh * 0.3, 0)], closed=False), SKs, stroke=4 * k, clip='rearshape')
        if S['marks'] == 'spots':
            for dx_, dy_, r_ in ((0.2, 0.62, 15), (0.44, 0.74, 11), (0.6, 0.52, 14), (0.8, 0.7, 9), (0.34, 0.42, 8)):
                late('rear', oval(RL * dx_, yb - bh * dy_, r_ * k, r_ * 0.86 * k, 14), MKr, clip='rearshape', a=0.8)
        elif S['marks'] == 'stripes':
            for i in range(5):
                x_ = RL * (0.1 + 0.18 * i)
                late('rear', pen([(x_ - 10 * k, ty_ - 20 * k, 0), (x_ + 12 * k, ty_ - 20 * k, 0), (x_ + 2 * k, yb - bh * 0.34, 6 * k)]), MKr, clip='rearshape', a=0.85)
        if tail in ('long', 'thick', 'coil'):                      # the tail stands at the END of the barrel
            for i in range(26):                                    # a chain of ovals: one curved tail in the skin
                u_ = i / 25
                A.add('rear', oval(RL * (0.9 + 0.3 * math.sin(u_ * 1.5)), ty_ + 18 * k - bh * 0.75 * u_ * u_ - 10 * k * u_, (20 - 7 * u_) * k, (20 - 7 * u_) * k), SK,
                      skin='free')
        elif tail == 'fluffy':
            A.add('rear', pen([(RL * 0.7, ty_ + 30 * k, 10 * k), (RL * 1.3, ty_ + 30 * k, 36 * k), (RL * 1.42, ty_ - bh * 0.7, 40 * k), (RL * 0.96, ty_ - bh * 0.4, 26 * k),
                               (RL * 0.7, ty_ + 4 * k, 10 * k)]), SK, skin='free')
        elif tail == 'stub':
            A.add('rear', squircle(RL * 1.0, ty_ + 24 * k, 24 * k, 22 * k), SK, skin='free')

    def on_back(near, sfx):
        """wings or a snail's house: once behind everything, once more (near) in front of the body for when the back faces the lens"""
        def add(*a_, **kw):
            A.add(*a_, near=near, **kw)
        if S['back'] == 'wings':                                       # a butterfly: two lobes a side, with eyes on them
            for sg, nm in ((-1, 'wing_l'), (1, 'wing_r')):
                ux, uy, lx, ly = sg * (bw + bh * 0.5), yt + bh * 0.06, sg * (bw + bh * 0.34), yb - bh * 0.34
                add(nm, squircle(lx, ly, bh * 0.4, bh * 0.3), tone(pal, WG, -0.12), name='lo_' + nm + sfx)
                add(nm, squircle(ux, uy, bh * 0.58, bh * 0.5), WG, name='up_' + nm + sfx)
                add(nm, squircle(ux + sg * bh * 0.08, uy - bh * 0.04, bh * 0.3, bh * 0.26), ACC, clip='up_' + nm + sfx)
                add(nm, oval(ux + sg * bh * 0.08, uy - bh * 0.04, bh * 0.14, bh * 0.12), 'paper', clip='up_' + nm + sfx, a=0.9)
                add(nm, oval(lx + sg * bh * 0.04, ly, bh * 0.15, bh * 0.11), ACC, clip='lo_' + nm + sfx)
                add(nm, pen([(ux - bh * 0.7, uy - bh * 0.6, 0), (ux + bh * 0.7, uy - bh * 0.6, 0), (ux + bh * 0.7, uy - bh * 0.4, 0), (ux - bh * 0.7, uy - bh * 0.3, 0)]),
                      tone(pal, WG, 0.3), clip='up_' + nm + sfx, a=0.5)
                if not near:
                    trail.append((nm, 1.2, 3.2))
        elif S['back'] == 'beewings':                                  # a bee, a fly, a dragonfly: small clear wings
            WGc = tone(pal, CL, 0.62)
            for sg, nm in ((-1, 'wing_l'), (1, 'wing_r')):
                add(nm, oval(sg * (bw + bh * 0.34), yt + bh * 0.3, bh * 0.4, bh * 0.17, sg * -24), WGc, a=0.9, name='up_' + nm + sfx)
                add(nm, oval(sg * (bw + bh * 0.26), yt + bh * 0.52, bh * 0.28, bh * 0.12, sg * 14), tone(pal, CL, 0.5), a=0.9)
                add(nm, pen([(sg * (bw + bh * 0.04), yt + bh * 0.42, 0), (sg * (bw + bh * 0.6), yt + bh * 0.2, 0)], closed=False), tone(pal, CL, 0.2), stroke=3 * k, a=0.7,
                      clip='up_' + nm + sfx)
                if not near:
                    trail.append((nm, 1.4, 5.0))
        elif S['back'] == 'house':                                     # a snail: the house on its back, a spiral on it
            hx, hy_, hr = (0.0, yb - bh * 0.95, bh * 0.66) if S['rear'] != 'none' else (bw * 1.0, yb - bh * 0.6, bh * 0.5)
            add('house', squircle(hx, hy_, hr, hr), CL, name='houseshape' + sfx)
            add('house', oval(hx, hy_, hr * 0.7, hr * 0.7), CLs, stroke=7 * k, clip='houseshape' + sfx)
            add('house', oval(hx + hr * 0.1, hy_ + hr * 0.06, hr * 0.36, hr * 0.36), CLs, stroke=7 * k, clip='houseshape' + sfx)
            add('house', oval(hx + hr * 0.14, hy_ + hr * 0.1, hr * 0.1, hr * 0.1), CLs, clip='houseshape' + sfx)
            add('house', oval(hx - hr * 0.4, hy_ - hr * 0.5, hr * 0.3, hr * 0.14, -30), 'paper', clip='houseshape' + sfx, a=0.3)
            for i in range(6):                                         # growth lines out to the rim, a few specks
                an = math.radians(200 + i * 34)
                add('house', pen([(hx + hr * 0.74 * math.cos(an), hy_ + hr * 0.74 * math.sin(an), 0), (hx + hr * 0.96 * math.cos(an), hy_ + hr * 0.96 * math.sin(an), 0)],
                                   closed=False), CLs, stroke=4 * k, clip='houseshape' + sfx, a=0.7)
            for dx, dy in ((-0.5, 0.2), (0.46, -0.5), (0.5, 0.4), (-0.2, 0.56)):
                add('house', oval(hx + hr * dx, hy_ + hr * dy, hr * 0.05, hr * 0.04), 'paper', clip='houseshape' + sfx, a=0.3)
            if not near:
                shade(A, 'house', 'houseshape' + sfx, CL2, hx - hr * 1.2, hx + hr * 1.2, hy_ + hr * 0.7, hr * 0.4, a=0.35)

    on_back(False, '')

    # ---- the one skin
    A.skin(SK, 13 * k)
    for a_, kw_ in _late:
        A.add(*a_, **kw_)

    if NK > 0:
        nw = (S['neck_w'] or S['body_w'] * 0.36) * k / 2
        A.add('body', pen([(-nw * 1.2, yt + 30 * k, 0), (nw * 1.2, yt + 30 * k, 0), (nw, hy + b * 0.5, 0), (-nw, hy + b * 0.5, 0)]), SK, name='neckcol', skin='only')

    # ---- legs and feet
    pants = CL2 if ('tee' in clothes or 'overalls' in clothes) else None
    for sg, nm in ((-1, 'foot_l'), (1, 'foot_r')):
        cx = sg * bw * 0.46
        fw = bw * 0.36
        if S['feet'] == 'none':                                    # a snail, a snake: the body rests on the ground
            continue
        if S['feet'] == 'talon':                                   # a bird: a thin leg and three toes
            TL = C['shoe'] or NOSE
            A.add(nm, pen([(cx, yb - 26 * k, 0), (cx, -6 * k, 0)], closed=False), TL, stroke=11 * k)
            for i in (-1, 0, 1):
                A.add(nm, pen([(cx, -8 * k, 0), (cx + i * fw * 0.8, 1 * k, 0)], closed=False), TL, stroke=10 * k)
                A.add(nm, oval(cx + i * fw * 0.8, 1 * k, 7 * k, 5.5 * k), TL)
                A.add(nm, oval(cx + i * fw * 0.92, 3 * k, 3 * k, 2.5 * k), tone(pal, TL, -0.35))
            A.add(nm, pen([(cx - 5 * k, yb - 20 * k, 0), (cx - 5 * k, -14 * k, 0)], closed=False), tone(pal, TL, 0.3), stroke=3 * k, a=0.6)
            continue
        if S['feet'] == 'dangle':                                  # an insect in the air: thin legs hang under the body
            DL = C['shoe'] or LINE
            for j, dx_ in enumerate((-0.5, 0.0, 0.5)):
                x_ = cx + dx_ * fw
                A.add(nm, pen([(x_, yb - 16 * k, 0), (x_ + sg * 6 * k, yb + 14 * k, None), (x_ + sg * (4 + 6 * j) * k, yb + (34 - 4 * j) * k, 0)], closed=False), DL,
                      stroke=6 * k)
                A.add(nm, oval(x_ + sg * (4 + 6 * j) * k, yb + (36 - 4 * j) * k, 6 * k, 4.5 * k), DL)
            continue
        if Lg > 0:
            A.add(nm, pen([(cx - fw * 0.62, yb - 24 * k, 6 * k), (cx + fw * 0.62, yb - 24 * k, 6 * k), (cx + fw * 0.56, -10 * k, 8 * k),
                           (cx - fw * 0.56, -10 * k, 8 * k)]), pants or LIMB, skin=None if (pants or LIMB != SK) else 'only')
        if S['feet'] == 'paw':
            A.add(nm, pen([(cx - fw + 6 * k, -40 * k, 16 * k), (cx + fw - 6 * k, -40 * k, 16 * k), (cx + fw, 2 * k, 13 * k), (cx - fw, 2 * k, 14 * k)]),
                  LIMB, skin='only' if LIMB == SK else None)
            A.add(nm, pen([(cx - fw * 0.7, -30 * k, 0), (cx, -24 * k, None), (cx + fw * 0.7, -30 * k, 0)], closed=False), tone(pal, LIMB, -0.13), stroke=4 * k)
            for i in range(3):
                tx = cx + (i - 1) * fw * 0.62
                A.add(nm, oval(tx, -6 * k, fw * 0.3, 10 * k), tone(pal, LIMB, -0.3))
                A.add(nm, oval(tx, -3 * k, fw * 0.14, 4 * k), tone(pal, LIMB, -0.42), a=0.6)
        else:
            top = -34 * k if S['feet'] == 'shoe' else -52 * k
            A.add(nm, pen([(cx - fw * 0.8, top, 14 * k), (cx + fw * 0.8, top, 14 * k), (cx + fw * 1.02, 2 * k, 12 * k), (cx - fw * 1.02, 2 * k, 12 * k)]),
                  SH, name='shoe_' + nm)
            A.add(nm, pen([(cx - fw * 1.2, -9 * k, 0), (cx + fw * 1.2, -9 * k, 0), (cx + fw * 1.2, 6 * k, 0), (cx - fw * 1.2, 6 * k, 0)]),
                  'paper', clip='shoe_' + nm, a=0.92)
            A.add(nm, oval(cx - fw * 0.3, top + 12 * k, fw * 0.3, 5 * k), 'paper', a=0.25)
            A.add(nm, pen([(cx - fw * 0.9, -12 * k, 0), (cx + fw * 0.9, -12 * k, 0)], closed=False), tone(pal, SH, -0.25), stroke=3 * k, clip='shoe_' + nm)
            for j in range(2):
                A.add(nm, pen([(cx - fw * 0.32, top + (14 + j * 9) * k, 0), (cx + fw * 0.32, top + (12 + j * 9) * k, 0)], closed=False),
                      'paper', stroke=3 * k, a=0.9)
            if Lg > 0:                                              # a sock above the shoe, a knee on a bare leg
                A.add(nm, pen([(cx - fw * 0.66, top - 12 * k, 5 * k), (cx + fw * 0.66, top - 12 * k, 5 * k), (cx + fw * 0.7, top + 6 * k, 3 * k),
                               (cx - fw * 0.7, top + 6 * k, 3 * k)]), 'paper')
                A.add(nm, pen([(cx - fw * 0.66, top - 5 * k, 0), (cx + fw * 0.66, top - 5 * k, 0)], closed=False), ACC, stroke=3 * k)

    # ---- body: tufts on the outline, the form, shade, belly, chest fur, marks
    if fur:
        for sg in (-1, 1):
            for j in range(2):
                y = yb - bh * (0.34 + 0.24 * j)
                A.add('body', pen([(sg * bw * 0.84, y - 22 * k, 0), (sg * (bw + 20 * k), y + 4 * k, 11 * k), (sg * bw * 0.84, y + 20 * k, 0)]), SK, skin='only')
    A.add('body', pen(body_verts(S['body'], bw, yb, yt)), SK, name='body', skin='only',
          keys={'breath': pen(body_verts(S['body'], bw, yb, yt, 5 * k))})
    shade(A, 'body', 'body', SKs, -bw * 1.3, bw * 1.3, yb - bh * 0.3, bh * 0.4, a=0.5)
    A.add('body', pen([(bw * 0.7, yb - bh * 0.9), (bw * 1.1, yb - bh * 0.9), (bw * 1.1, yb - bh * 0.3), (bw * 0.86, yb - bh * 0.3)]), SKl, clip='body', a=0.22,
          on='outline')
    A.add('body', pen([(-bw * 1.1, yb - bh * 0.8), (-bw * 0.8, yb - bh * 0.8), (-bw * 0.9, yb - bh * 0.2), (-bw * 1.1, yb - bh * 0.2)]), SKs, clip='body', a=0.3,
          on='outline')
    if mz_ in BEAKS:                                               # breast feathers
        for i in range(3):
            fx_ = (i - 1) * bw * 0.34
            A.add('body', pen([(fx_ - bw * 0.14, yt + bh * 0.3, 0), (fx_, yt + bh * 0.38, None), (fx_ + bw * 0.14, yt + bh * 0.3, 0)], closed=False), SKs, stroke=4 * k, clip='body')
    if S['belly'] and not human:
        A.add('body', pen([(-bw * 0.56, yb - 10 * k, bw * 0.36), (bw * 0.6, yb - 8 * k, bw * 0.38), (bw * 0.5, yt + bh * 0.24, bw * 0.48),
                           (-bw * 0.44, yt + bh * 0.26, bw * 0.42)]), SK2, clip='body', name='belly')
        shade(A, 'body', 'belly', SK2s, -bw, bw, yb - bh * 0.26, bh * 0.3, a=0.7)
        for sg in (-1, 1):
            A.add('body', pen([(sg * bw * 0.12, yb - bh * 0.26), (sg * bw * 0.2, yb - bh * 0.2), (sg * bw * 0.13, yb - bh * 0.15)], closed=False),
                  SK2s, stroke=4 * k)
    if S['belly'] and not human and not fur:                      # smooth skin: creases across the belly
        for j in range(3):
            y = yb - bh * (0.2 + 0.14 * j)
            A.add('body', pen([(-bw * 0.3, y, 0), (0, y + 7 * k, None), (bw * 0.3, y, 0)], closed=False), SK2s, stroke=3.5 * k, clip='belly')
    marks = S['marks']
    MK, MKl = (C['mark'] or tone(pal, SK, -0.2)), tone(pal, SK, 0.16)
    if marks == 'spots':
        for sg, dx, dy, r in ((-1, 0.8, 0.5, 15), (-1, 0.66, 0.72, 9), (1, 0.82, 0.62, 13), (1, 0.7, 0.4, 8)):
            A.add('body', oval(sg * bw * dx, yb - bh * dy, r * k, r * 0.86 * k, 14 * sg), MK, clip='body', a=0.8)
        A.add('body', oval(-bw * 0.74, yb - bh * 0.3, 6 * k, 5 * k), MKl, clip='body', a=0.7)
        A.add('body', oval(bw * 0.78, yb - bh * 0.24, 7 * k, 6 * k), MKl, clip='body', a=0.7)
    if marks == 'spots' and NK > 0:
        for j in range(4):
            A.add('body', oval((-0.4 + 0.8 * (j % 2)) * (S['neck_w'] or S['body_w'] * 0.36) * k / 2, yt - NK * (0.1 + 0.24 * j), 11 * k, 13 * k, 20), MK, clip='neckcol',
                  a=0.8, on='outline')
    if marks == 'stripes' and NK > 0:
        for j in range(4):
            y = yt - NK * (0.05 + 0.25 * j)
            A.add('body', pen([(-bw, y - 9 * k, 0), (bw, y - 9 * k, 0), (bw, y + 9 * k, 0), (-bw, y + 9 * k, 0)]), MK, clip='neckcol', a=0.85, on='outline')
    if marks == 'spots':
        pass
    elif marks == 'stripes':
        for sg in (-1, 1):
            for j in range(3):
                y = yb - bh * (0.3 + 0.2 * j)
                A.add('body', pen([(sg * bw * 1.1, y - 10 * k, 0), (sg * bw * 0.62, y + 2 * k, 7 * k), (sg * bw * 1.1, y + 14 * k, 0)]), MK, clip='body', a=0.85)
    elif marks == 'rings':                                         # bands right round the body: a bee, a caterpillar
        for j in range(4):
            y = yb - bh * (0.14 + 0.21 * j)
            A.add('body', pen([(-bw * 1.2, y - bh * 0.06, 0), (0, y - bh * 0.03, None), (bw * 1.2, y - bh * 0.06, 0), (bw * 1.2, y + bh * 0.04, 0), (0, y + bh * 0.07, None),
                               (-bw * 1.2, y + bh * 0.04, 0)]), MK, clip='body', a=0.9, on='outline')
            A.add('body', pen([(-bw * 0.7, y - bh * 0.035, 0), (-bw * 0.3, y - bh * 0.02, 0)], closed=False), MKl, stroke=3 * k, clip='body', a=0.5)
            A.add('body', pen([(bw * 0.5, y + bh * 0.075, 0), (bw * 1.1, y + bh * 0.05, 0)], closed=False), SKs, stroke=3 * k, clip='body', a=0.6)
    if not fur and not human and not S['belly']:                  # a hard, glossy body (an insect, a worm): a long light, a glint, specks
        A.add('body', pen([(-bw * 0.62, yt + bh * 0.2, 0), (-bw * 0.7, yt + bh * 0.5, None), (-bw * 0.6, yb - bh * 0.16, 0)], closed=False), SKl, stroke=7 * k,
              clip='body', a=0.4)
        A.add('body', oval(-bw * 0.4, yt + bh * 0.16, bw * 0.16, bh * 0.03, -14), 'paper', clip='body', a=0.3)
        for dx, dy in ((0.5, 0.3), (0.62, 0.52), (0.44, 0.7), (-0.3, 0.84)):
            A.add('body', oval(bw * dx, yb - bh * dy, 4 * k, 3.4 * k), SKs, clip='body', a=0.7)
    if not S['arms']:                                              # no arms: the body is told by its segments
        for j in range(5):
            y = yb - bh * (0.1 + 0.17 * j)
            A.add('body', pen([(-bw * 1.1, y, 0), (0, y + 6 * k, None), (bw * 1.1, y, 0)], closed=False), SKs, stroke=3.5 * k, clip='body', a=0.55, on='outline')
            A.add('body', pen([(-bw * 0.7, y + 9 * k, 0), (-bw * 0.36, y + 12 * k, 0)], closed=False), SKl, stroke=3 * k, clip='body', a=0.4)
            for sg in (-1, 1):
                A.add('body', pen([(sg * bw * 0.9, y - 12 * k), (sg * bw * 0.8, y), (sg * bw * 0.9, y + 12 * k)], closed=False), SKs, stroke=3 * k, clip='body', a=0.5)
    if S['feet'] == 'none':                                        # no feet: a soft foot spreads on the ground
        A.add('body', pen([(-bw * 1.2, yb - 22 * k, 0), (0, yb - 12 * k, None), (bw * 1.2, yb - 22 * k, 0), (bw * 1.2, yb + 20 * k, 0), (-bw * 1.2, yb + 20 * k, 0)]),
              SKs, clip='body', a=0.5)
        for i in range(5):
            A.add('body', oval((i - 2) * bw * 0.36, yb - 6 * k, 5 * k, 3 * k), SKl, clip='body', a=0.5)
    if S['chest'] and fur:
        zy = yt + bh * 0.2
        A.add('body', pen([(-bw * 0.5, zy, 0), (-bw * 0.3, zy + 34 * k, 5 * k), (-bw * 0.1, zy + 6 * k, 0), (bw * 0.1, zy + 38 * k, 5 * k),
                           (bw * 0.3, zy + 6 * k, 0), (bw * 0.46, zy + 32 * k, 5 * k), (bw * 0.62, zy - 4 * k, 0)]), SK, clip='body')
    if not human:
        for sg in (-1, 1):
            for j in range(2):
                y = yb - bh * (0.22 + 0.3 * j)
                A.add('body', pen([(sg * bw * 0.84, y - 14 * k), (sg * bw * 0.76, y), (sg * bw * 0.84, y + 13 * k)], closed=False), SKs, stroke=4 * k)

    # ---- clothes: drawn larger than the body and cut by it
    yw = yb - bh * 0.4                                            # the waist
    big = bw * 1.6
    if 'tee' in clothes or 'overalls' in clothes or 'dress' in clothes:
        A.add('body', pen([(-big, yt - 30 * k, 0), (big, yt - 30 * k, 0), (big, yb + 20 * k, 0), (-big, yb + 20 * k, 0)]), CL, clip='body', name='top', on='outline')
        shade(A, 'body', ('top', 'body'), CLs, -big, big, yw - bh * 0.1, bh * 0.2, a=0.6)
        A.add('body', pen([(-bw * 0.26, yt - 6 * k, 0), (0, yt + 30 * k, None), (bw * 0.26, yt - 6 * k, 0)]), SK, clip='body')
        A.add('body', pen([(-bw * 0.3, yt + 2 * k, 0), (0, yt + 38 * k, None), (bw * 0.3, yt + 2 * k, 0)], closed=False), CLs, stroke=5 * k, clip='body')
        for sg in (-1, 1):                                          # a collar
            A.add('body', pen([(sg * bw * 0.3, yt - 2 * k, 0), (sg * bw * 0.02, yt + 34 * k, 3 * k), (sg * bw * 0.44, yt + 40 * k, 6 * k), (sg * bw * 0.6, yt + 4 * k, 0)]),
                  'paper', clip='body', a=0.95)
    if 'tee' in clothes:
        A.add('body', pen([(-big, yw, 0), (big, yw, 0), (big, yb + 20 * k, 0), (-big, yb + 20 * k, 0)]), CL2, clip='body', name='pants', on='outline')
        shade(A, 'body', ('pants', 'body'), CL2s, -big, big, yb - bh * 0.16, bh * 0.2, a=0.6)
        A.add('body', pen([(-big, yw, 0), (big, yw, 0)], closed=False), CL2s, stroke=5 * k, clip='body', on='outline')
        for j in range(2):                                         # two stripes across the chest
            y = yt + bh * (0.3 + 0.1 * j)
            A.add('body', pen([(-big, y, 0), (big, y, 0), (big, y + 12 * k, 0), (-big, y + 12 * k, 0)]), ACC, clip='body', a=0.95, on='outline')
        A.add('body', pen([(0, yw + 6 * k, 0), (0, yb, 0)], closed=False), CL2s, stroke=4 * k, clip='body')
    if 'overalls' in clothes:
        yo = yt + bh * 0.4
        A.add('body', pen([(-big, yw, 0), (big, yw, 0), (big, yb + 20 * k, 0), (-big, yb + 20 * k, 0)]), CL2, clip='body', name='pants', on='outline')
        A.add('body', pen([(-bw * 0.46, yo, 12 * k), (bw * 0.46, yo, 12 * k), (bw * 0.56, yw + 10 * k, 0), (-bw * 0.56, yw + 10 * k, 0)]), CL2, clip='body', name='bib')
        shade(A, 'body', ('pants', 'body'), CL2s, -big, big, yb - bh * 0.16, bh * 0.2, a=0.6)
        for sg in (-1, 1):
            A.add('body', pen([(sg * bw * 0.4, yo + 8 * k, 4 * k), (sg * bw * 0.24, yo + 8 * k, 4 * k), (sg * bw * 0.44, yt - 20 * k, 0),
                               (sg * bw * 0.64, yt - 20 * k, 0)]), CL2, clip='body')
            A.add('body', oval(sg * bw * 0.33, yo + 16 * k, 8 * k, 8 * k), ACC, clip='body')
            A.add('body', oval(sg * bw * 0.33, yo + 16 * k, 3 * k, 3 * k), CL2s, clip='body')
        A.add('body', pen([(-bw * 0.2, yo + 34 * k, 5 * k), (bw * 0.2, yo + 34 * k, 5 * k), (bw * 0.17, yo + 70 * k, 10 * k), (-bw * 0.17, yo + 70 * k, 10 * k)]),
              CL2s, clip='body')
        A.add('body', pen([(-bw * 0.2, yo + 38 * k, 0), (bw * 0.2, yo + 38 * k, 0)], closed=False), tone(pal, CL2, 0.3), stroke=3 * k, clip='body')
        A.add('body', pen([(0, yw + 30 * k, 0), (0, yb, 0)], closed=False), CL2s, stroke=4 * k, clip='body')
    if 'dress' in clothes:
        A.add('body', pen([(-bw * 0.8, yw - 10 * k, 10 * k), (bw * 0.8, yw - 10 * k, 10 * k), (bw * 1.3, yb + 6 * k, 22 * k), (-bw * 1.3, yb + 6 * k, 22 * k)]),
              CL, name='skirt', on='outline')
        shade(A, 'body', 'skirt', CLs, -big, big, yb - bh * 0.16, bh * 0.24, a=0.6)
        A.add('body', pen([(-big, yb - 22 * k, 0), (big, yb - 22 * k, 0), (big, yb - 10 * k, 0), (-big, yb - 10 * k, 0)]), ACC, clip='skirt', on='outline')
        for i in range(5):
            A.add('body', oval((i - 2) * bw * 0.42, yw + bh * (0.1 + 0.07 * (i % 2)), 7 * k, 7 * k), 'paper', clip='skirt', a=0.85)
        A.add('body', pen([(-bw * 0.8, yw - 8 * k, 0), (bw * 0.8, yw - 8 * k, 0)], closed=False), ACC, stroke=7 * k, on='outline')
        for sg in (-1, 1):
            A.add('body', pen([(sg * bw * 0.4, yw - 6 * k, 0), (sg * bw * 0.62, yb + 2 * k, 0)], closed=False), CLs, stroke=3 * k, clip='skirt')
    if 'shell' in clothes:                                         # a shell on the back, its rim seen from the front
        A.add('body', pen([(-big, yt - 20 * k, 0), (big, yt - 20 * k, 0), (big, yb + 20 * k, 0), (-big, yb + 20 * k, 0)]), CL, clip='body', on='back', name='shell')
        for dx, dy, r in ((0, 0.52, 0.3), (-0.5, 0.7, 0.2), (0.5, 0.7, 0.2), (-0.46, 0.3, 0.2), (0.46, 0.3, 0.2), (0, 0.16, 0.18), (0, 0.86, 0.18)):
            A.add('body', squircle(bw * dx, yb - bh * dy, bw * r, bh * r * 0.8), CLs, clip='body', on='back')
            A.add('body', oval(bw * (dx - 0.06), yb - bh * (dy + 0.06), bw * r * 0.4, bh * r * 0.2, -20), 'paper', clip='body', on='back', a=0.18)
        for sg in (-1, 1):
            A.add('body', pen([(sg * bw * 1.3, yt, 0), (sg * bw * 0.74, yt + bh * 0.1, bw * 0.3), (sg * bw * 0.8, yb - bh * 0.1, bw * 0.3), (sg * bw * 1.3, yb, 0)]), CL, clip='body')
    if 'elytra' in clothes:                                        # a ladybird's wing cases: the back, spotted, parted down the middle
        A.add('body', pen([(-big, yt - 20 * k, 0), (big, yt - 20 * k, 0), (big, yb + 20 * k, 0), (-big, yb + 20 * k, 0)]), CL, clip='body', on='back')
        A.add('body', pen([(0, yt, 0), (0, yb, 0)], closed=False), LINE, stroke=5 * k, clip='body', on='back', a=0.8)
        for dx, dy, r in ((-0.5, 0.72, 0.17), (0.5, 0.72, 0.17), (-0.42, 0.4, 0.2), (0.42, 0.4, 0.2), (-0.56, 0.14, 0.13), (0.56, 0.14, 0.13)):
            A.add('body', oval(bw * dx, yb - bh * dy, bw * r, bw * r), LINE, clip='body', on='back')
        A.add('body', oval(-bw * 0.4, yb - bh * 0.84, bw * 0.3, bh * 0.07, -16), 'paper', clip='body', on='back', a=0.25)
        for sg in (-1, 1):
            A.add('body', pen([(sg * bw * 1.3, yt, 0), (sg * bw * 0.6, yt + bh * 0.06, bw * 0.3), (sg * bw * 0.72, yb - bh * 0.06, bw * 0.3), (sg * bw * 1.3, yb, 0)]),
                  CL, clip='body', name='case%+d' % sg)
            A.add('body', oval(sg * bw * 0.86, yb - bh * 0.62, bw * 0.15, bw * 0.15), LINE, clip='case%+d' % sg)
            A.add('body', oval(sg * bw * 0.88, yb - bh * 0.28, bw * 0.12, bw * 0.12), LINE, clip='case%+d' % sg)
    if 'vest' in clothes:
        A.add('body', pen([(-big, yt - 20 * k, 0), (big, yt - 20 * k, 0), (big, yb - bh * 0.16, 0), (-big, yb - bh * 0.16, 0)]), CL, clip='body', on='back')
        for sg, nm in ((-1, 'vest_l'), (1, 'vest_r')):
            A.add('body', pen([(sg * big, yt - 20 * k, 0), (sg * bw * 0.16, yt - 20 * k, 0), (sg * bw * 0.42, yt + bh * 0.56, 34 * k),
                               (sg * bw * 0.6, yb - bh * 0.16, 18 * k), (sg * big, yb - bh * 0.16, 0)]), CL, clip='body', name=nm)
            shade(A, 'body', (nm, 'body'), CLs, min(sg * big, 0), max(sg * big, 0), yb - bh * 0.36, bh * 0.22, a=0.7)
            A.add('body', pen([(sg * bw * 0.16, yt - 20 * k, 0), (sg * bw * 0.42, yt + bh * 0.56, 34 * k), (sg * bw * 0.6, yb - bh * 0.16, 18 * k)], closed=False),
                  'paper', stroke=5 * k, clip='body', a=0.9)
        for j in range(2):
            A.add('body', oval(-bw * 0.52, yt + bh * (0.4 + 0.16 * j), 6 * k, 6 * k), ACC, clip='body')

    A.add('body', pen([(-bw * 1.4, yt - 10 * k, 0), (bw * 1.4, yt - 10 * k, 0), (bw * 1.4, yt + 30 * k, 0), (0, yt + 52 * k, None), (-bw * 1.4, yt + 30 * k, 0)]),
          tone(pal, 'ink', 0.0), clip='body', a=0.13, on='outline')         # the head's shadow on the chest

    # ---- round the neck
    if 'scarf' in clothes:
        yn = yt + 22 * k
        A.add('neck', pen([(-bw * 0.86, yn - 30 * k, 14 * k), (bw * 0.9, yn - 34 * k, 14 * k), (bw * 0.86, yn + 22 * k, 20 * k), (-bw * 0.82, yn + 26 * k, 20 * k)]),
              CL, name='band', on='outline')
        shade(A, 'neck', 'band', CLs, -bw, bw, yn + 4 * k, 30 * k, a=0.8)
        for i in range(3):
            x = (-0.1 + i * 0.34) * bw
            A.add('neck', pen([(x, yn - 44 * k, 0), (x + 14 * k, yn - 44 * k, 0), (x + 2 * k, yn + 36 * k, 0), (x - 12 * k, yn + 36 * k, 0)]), 'paper', clip='band', a=0.9)
        A.add('neck_tail', pen([(-bw * 0.52, yn + 10 * k, 6 * k), (-bw * 0.34, yn + 10 * k, 6 * k), (-bw * 0.26, yn + 86 * k, 9 * k), (-bw * 0.5, yn + 90 * k, 9 * k)]),
              CL, name='stail')
        A.add('neck_tail', pen([(-bw * 0.6, yn + 60 * k, 0), (-bw * 0.2, yn + 58 * k, 0), (-bw * 0.2, yn + 70 * k, 0), (-bw * 0.6, yn + 72 * k, 0)]), 'paper', clip='stail', a=0.9)
        A.add('neck', oval(-bw * 0.42, yn + 10 * k, 19 * k, 16 * k, -12), CLs)
        A.add('neck', oval(-bw * 0.43, yn + 7 * k, 12 * k, 9 * k, -12), CL)
        trail.append(('neck_tail', 1.6, 2.6))
    if 'bow' in clothes:
        yn = yt + 34 * k
        for sg in (-1, 1):
            A.add('neck', pen([(0, yn, 4 * k), (sg * 44 * k, yn - 24 * k, 10 * k), (sg * 48 * k, yn + 24 * k, 10 * k)]), ACC)
            A.add('neck', pen([(sg * 10 * k, yn, 0), (sg * 34 * k, yn - 8 * k, 0)], closed=False), tone(pal, ACC, -0.2), stroke=3 * k)
        A.add('neck', squircle(0, yn, 11 * k, 12 * k), tone(pal, ACC, -0.18))

    # ---- head: ears behind, the head, its shade and light, cheeks
    ears = S['ears']

    def ear_shapes(sg, nm, ahead):
        """one ear's shapes: behind the head, and again in front of it for when the ear faces the lens"""
        def put(part, shape, colour, **kw):
            if ahead:
                kw = dict(kw, on=dict(A.parts[nm]['on'], vis='ahead'), skin=None)
                if 'name' in kw:
                    kw['name'] += '_a'
                if isinstance(kw.get('clip'), str):
                    kw['clip'] += '_a'
            A.add(part, shape, colour, **kw)
        ex = sg * a * 0.72
        ty = hy - b
        if ears == 'round':
            put(nm, pen([(ex - 30 * k, ty - 26 * k, 24 * k), (ex + 30 * k, ty - 30 * k, 24 * k), (ex + 34 * k, ty + 34 * k, 8 * k), (ex - 34 * k, ty + 38 * k, 8 * k)]), EAR, skin='only' if EAR == SK else None)
            put(nm, pen([(ex - 17 * k, ty - 14 * k, 14 * k), (ex + 17 * k, ty - 16 * k, 14 * k), (ex + 18 * k, ty + 24 * k, 5 * k), (ex - 18 * k, ty + 26 * k, 5 * k)]), EIN)
        elif ears == 'pointed':
            put(nm, pen([(ex - 44 * k, ty + 40 * k, 0), (ex + sg * 12 * k, ty - 66 * k, 12 * k), (ex + 44 * k, ty + 36 * k, 0)]), EAR, skin='only' if EAR == SK else None)
            put(nm, pen([(ex - 22 * k, ty + 34 * k, 0), (ex + sg * 8 * k, ty - 38 * k, 8 * k), (ex + 24 * k, ty + 32 * k, 0)]), EIN)
        elif ears == 'long':
            put(nm, pen([(ex - 26 * k, ty + 40 * k, 0), (ex - 30 * k + sg * 10 * k, ty - 130 * k, 26 * k), (ex + 30 * k + sg * 10 * k, ty - 134 * k, 26 * k), (ex + 26 * k, ty + 40 * k, 0)]),
                  EAR, skin='only' if EAR == SK else None)
            put(nm, pen([(ex - 12 * k, ty + 30 * k, 0), (ex - 14 * k + sg * 10 * k, ty - 108 * k, 12 * k), (ex + 14 * k + sg * 10 * k, ty - 110 * k, 12 * k), (ex + 12 * k, ty + 30 * k, 0)]), EIN)
            (trail.append if not ahead else (lambda _: None))((nm, 1.1, 3.0 + 0.3 * sg))
        elif ears == 'floppy':
            fx = sg * a * 0.92
            put(nm, pen([(fx - 30 * k, ty + 10 * k, 20 * k), (fx + 30 * k, ty + 10 * k, 20 * k), (fx + sg * 44 * k + 26 * k, ty + b * 1.16, 26 * k),
                           (fx + sg * 44 * k - 26 * k, ty + b * 1.2, 26 * k)]), tone(pal, SK, -0.24), name='flop_' + nm)
            if not ahead:
                shade(A, nm, 'flop_' + nm, tone(pal, SK, -0.36), fx - 90 * k, fx + 90 * k, ty + b * 0.86, b * 0.4, a=0.7)
            (trail.append if not ahead else (lambda _: None))((nm, 1.2, 2.8 + 0.3 * sg))
        elif ears == 'big':                                         # a mouse's or a monkey's round ears at the sides
            bx_, by_ = sg * a * 1.02, hy - b * 0.5
            put(nm, squircle(bx_, by_, a * 0.44, a * 0.46), EAR, skin='only' if EAR == SK else None)
            put(nm, squircle(bx_ + sg * a * 0.04, by_ + a * 0.02, a * 0.28, a * 0.3), EIN)
            put(nm, oval(bx_ - a * 0.08, by_ - a * 0.14, a * 0.1, a * 0.05, -20), 'paper', a=0.25)
        elif ears == 'bump':                                        # a frog's eye mounds on top of the head
            mx = sg * S['eye_gap'] * k / 2
            put(nm, squircle(mx, hy + b * S['eye_y'] - 6 * k, S['eye'] * k * 1.42, S['eye'] * k * 1.5), SK, skin='only')
            put(nm, oval(mx - 10 * k, hy + b * S['eye_y'] - S['eye'] * k * 1.2, S['eye'] * k * 0.5, 6 * k, -10), SKl, a=0.35)
        elif ears == 'side':
            sx_ = sg * a * 0.98
            put(nm, squircle(sx_, hy + b * 0.08, 20 * k, 26 * k), SK, skin='only')
            put(nm, oval(sx_ + sg * 3 * k, hy + b * 0.08, 8 * k, 13 * k), SKs, a=0.8)

    for sg, nm in ((-1, 'ear_l'), (1, 'ear_r')):
        ear_shapes(sg, nm, False)
    if hair == 'tuft':
        for i, (x0, x1, top) in enumerate(((-0.5, -0.26, 1.2), (-0.34, -0.08, 1.3), (-0.16, 0.06, 1.18))):
            A.add('hair', pen([(x0 * a, hy - b * 0.94, 0), ((x0 + x1) / 2 * a + i * 6 * k, hy - b * top, 10 * k), (x1 * a, hy - b * 0.94, 0)]), SK, skin='only')
        trail.append(('hair', 0.7, 6.0))
    A.add('head', T(head_verts(S['head'], a, b), 0, hy), SK, name='head', skin=True)
    A.add('head', T([(-a * 0.86, -b * 0.94), (-a * 0.2, -b * 0.98), (-a * 0.36, -b * 0.6), (-a * 0.82, -b * 0.5)], 0, hy), SKl, clip='head', a=0.3)
    shade(A, 'head', 'head', SKs, -a * 1.2, a * 1.2, hy + b * 0.66, b * 0.5, a=0.5)
    A.add('head', oval(-a * 0.5, hy - b * 0.86, a * 0.07, a * 0.035, -24), 'paper', clip='head', a=0.3)
    A.add('head', pen([(a * 0.8, hy - b * 0.7), (a * 1.2, hy - b * 0.7), (a * 1.2, hy + b * 0.3), (a * 0.9, hy + b * 0.3)]), SKl, clip='head', a=0.22, on='outline')
    MSK = C['mask'] or (tone(pal, SK, -0.5) if S['mask'] == 'eyes' else SK2)
    if S['mask'] == 'face':                                        # a lighter face: a monkey, an owl, a penguin
        A.add('head', pen([(-a * 0.8, hy - b * 0.56, a * 0.5), (-a * 0.04, hy - b * 0.5, a * 0.14), (0, hy - b * 0.36, a * 0.1), (a * 0.04, hy - b * 0.5, a * 0.14),
                           (a * 0.8, hy - b * 0.56, a * 0.5), (a * 0.7, hy + b * 1.1, a * 0.4), (-a * 0.7, hy + b * 1.1, a * 0.4)]), MSK, clip='head', name='mask')
    elif S['mask'] == 'eyes':                                      # a dark patch round each eye: a panda, a raccoon
        for sg in (-1, 1):
            A.add('head', squircle(sg * S['eye_gap'] * k / 2 * 1.06, hy + b * S['eye_y'] + 8 * k, S['eye'] * k * 1.45, S['eye'] * k * S['eye_tall'] * 1.5, sg * 22), MSK,
                  clip='head')
    if marks == 'spots':
        for dx, dy, r in ((-0.52, -0.8, 17), (-0.24, -0.9, 10), (0.34, -0.84, 15), (0.62, -0.7, 9), (0.08, -0.74, 7)):
            A.add('head', oval(a * dx, hy + b * dy, r * k, r * 0.8 * k, 10), MK, clip='head', a=0.8)
        for dx, dy, r in ((-0.74, -0.5, 6), (0.8, -0.44, 7), (-0.06, -0.92, 5)):
            A.add('head', oval(a * dx, hy + b * dy, r * k, r * 0.8 * k), MKl, clip='head', a=0.7)
    elif marks == 'stripes':
        for i, dx in enumerate((-0.34, 0.0, 0.34)):
            A.add('head', pen([(a * dx - 16 * k, hy - b * 1.1, 0), (a * dx + 16 * k, hy - b * 1.1, 0), (a * dx * 1.1, hy - b * (0.56 + 0.1 * (i == 1)), 8 * k)]),
                  MK, clip='head', a=0.85)
        for sg in (-1, 1):
            for j in range(2):
                y = hy + b * (-0.2 + 0.26 * j)
                A.add('head', pen([(sg * a * 1.1, y - 12 * k, 0), (sg * a * 0.66, y, 7 * k), (sg * a * 1.1, y + 12 * k, 0)]), MK, clip='head', a=0.85)
    if S['cheeks']:
        A.add('cheeks', oval(-a * 0.74, hy + b * 0.22, a * 0.15, a * 0.095), CHK, clip='head', a=0.6)
        A.add('cheeks', oval(a * 0.76, hy + b * 0.2, a * 0.16, a * 0.1), CHK, clip='head', a=0.6)
    if S['freckles']:
        for sg in (-1, 1):
            for dx, dy in ((0.5, 0.1), (0.6, 0.18), (0.44, 0.2)):
                A.add('cheeks', oval(sg * a * dx, hy + b * dy, 3.2 * k, 3.2 * k), tone(pal, SK, -0.3), clip='head')
    if not human:
        for dx in (-0.1, 0.0, 0.1):
            A.add('head', pen([(dx * a - 3 * k, hy - b * 0.9, 0), (dx * a, hy - b * 0.82, 0)], closed=False), SKs, stroke=4 * k)

    # ---- muzzle, nose, mouth
    my = hy + b * 0.46
    mz = S['muzzle']
    mclip = None
    if mz == 'slab':
        A.add('muzzle', pen([(-a * 0.62, hy + b * 0.02, a * 0.32), (a * 0.64, hy, a * 0.34), (a * 0.74, hy + b * 0.92, a * 0.26), (-a * 0.7, hy + b * 0.95, a * 0.26)]),
              SK2, name='muzzle')
        shade(A, 'muzzle', 'muzzle', SK2s, -a, a, hy + b * 0.72, b * 0.34, a=0.6)
    elif mz == 'round':
        A.add('muzzle', oval(0, hy + b * 0.5, a * 0.44, b * 0.36), SK2, name='muzzle')
        shade(A, 'muzzle', 'muzzle', SK2s, -a, a, hy + b * 0.68, b * 0.3, a=0.6)
    elif mz == 'pointed':                                          # a fox, a wolf, a deer: it narrows to the nose
        A.add('muzzle', pen([(-a * 0.5, hy + b * 0.06, a * 0.3), (a * 0.52, hy + b * 0.04, a * 0.3), (a * 0.3, hy + b * 0.9, a * 0.26), (-a * 0.3, hy + b * 0.92, a * 0.26)]),
              SK2, name='muzzle')
        shade(A, 'muzzle', 'muzzle', SK2s, -a, a, hy + b * 0.72, b * 0.34, a=0.6)
    elif mz == 'wide':                                             # a hippo: wider than the head, round, heavy
        A.add('muzzle', pen([(-a * 0.8, hy + b * 0.0, a * 0.4), (a * 0.82, hy - b * 0.02, a * 0.42), (a * 0.9, hy + b * 0.96, a * 0.4), (-a * 0.88, hy + b * 0.98, a * 0.4)]),
              SK2, name='muzzle')
        shade(A, 'muzzle', 'muzzle', SK2s, -a * 1.2, a * 1.2, hy + b * 0.74, b * 0.36, a=0.6)
        for sg in (-1, 1):                                          # the bumps of the nostrils on top
            A.add('muzzle', oval(sg * a * 0.36, hy + b * 0.1, a * 0.16, b * 0.1), SKl, a=0.5)
    elif mz == 'long':                                             # a crocodile: long, low, with teeth along the lip
        A.add('muzzle', pen([(-a * 0.76, hy + b * 0.2, a * 0.26), (a * 0.78, hy + b * 0.18, a * 0.26), (a * 0.84, hy + b * 0.9, a * 0.22), (-a * 0.82, hy + b * 0.92, a * 0.22)]),
              SK2, name='muzzle')
        shade(A, 'muzzle', 'muzzle', SK2s, -a * 1.2, a * 1.2, hy + b * 0.76, b * 0.3, a=0.6)
        for i in range(7):
            x = (-0.6 + 0.2 * i) * a
            A.add('muzzle', pen([(x - 7 * k, hy + b * 0.66, 0), (x + 7 * k, hy + b * 0.66, 0), (x, hy + b * 0.66 + 13 * k, 2 * k)]), 'paper', clip='muzzle')
        for sg in (-1, 1):
            A.add('muzzle', oval(sg * a * 0.3, hy + b * 0.24, a * 0.13, b * 0.09), SKl, a=0.5)
    elif mz == 'disc':                                             # a pig: a flat round snout
        A.add('muzzle', oval(0, hy + b * 0.42, a * 0.4, b * 0.3), SK2, name='muzzle')
        shade(A, 'muzzle', 'muzzle', SK2s, -a, a, hy + b * 0.58, b * 0.24, a=0.6)
        A.add('muzzle', oval(-a * 0.1, hy + b * 0.27, a * 0.16, b * 0.06, -6), 'paper', a=0.3, clip='muzzle')
    elif mz == 'bill':                                             # a duck: a wide flat bill, rounder at the tip
        A.add('muzzle', pen([(-a * 0.36, hy + b * 0.2, a * 0.14), (a * 0.36, hy + b * 0.2, a * 0.14), (a * 0.44, hy + b * 0.6, a * 0.2), (-a * 0.44, hy + b * 0.6, a * 0.2)]),
              NOSE, name='muzzle')
        shade(A, 'muzzle', 'muzzle', tone(pal, NOSE, -0.2), -a, a, hy + b * 0.48, b * 0.3, a=0.7)
        A.add('muzzle', oval(-a * 0.1, hy + b * 0.27, a * 0.14, a * 0.035, -6), 'paper', a=0.4)
        for sg in (-1, 1):
            A.add('muzzle', oval(sg * a * 0.08, hy + b * 0.3, 3.4 * k, 4.4 * k), tone(pal, NOSE, -0.4))
    elif mz == 'hook':                                             # a parrot, an owl, a toucan: it curves down to a point
        A.add('muzzle', pen([(-a * 0.3, hy + b * 0.12, a * 0.12), (a * 0.3, hy + b * 0.12, a * 0.12), (a * 0.16, hy + b * 0.56, a * 0.1), (0, hy + b * 0.82, a * 0.05),
                             (-a * 0.16, hy + b * 0.56, a * 0.1)]), NOSE, name='muzzle')
        shade(A, 'muzzle', 'muzzle', tone(pal, NOSE, -0.2), -a, a, hy + b * 0.5, b * 0.4, a=0.7)
        A.add('muzzle', oval(-a * 0.1, hy + b * 0.2, a * 0.1, a * 0.035, -8), 'paper', a=0.4)
        for sg in (-1, 1):
            A.add('muzzle', oval(sg * a * 0.08, hy + b * 0.24, 3.4 * k, 4.4 * k), tone(pal, NOSE, -0.4))
    elif mz == 'beak':
        A.add('muzzle', pen([(-a * 0.3, hy + b * 0.18, a * 0.1), (a * 0.3, hy + b * 0.18, a * 0.1), (a * 0.2, hy + b * 0.62, a * 0.12), (-a * 0.2, hy + b * 0.62, a * 0.12)]),
              NOSE, name='muzzle')
        shade(A, 'muzzle', 'muzzle', tone(pal, NOSE, -0.2), -a, a, hy + b * 0.44, b * 0.3, a=0.7)
        A.add('muzzle', oval(-a * 0.1, hy + b * 0.25, a * 0.1, a * 0.035, -8), 'paper', a=0.4)
        for sg in (-1, 1):
            A.add('muzzle', oval(sg * a * 0.07, hy + b * 0.3, 3.4 * k, 4.4 * k), tone(pal, NOSE, -0.4))
    elif mz == 'trunk':
        tusks = S['teeth'] == 'tusks'
        mouth(A, 'muzzle', 0, hy + b * 0.62, a * 0.62, teeth=None)
        if tusks:                                                  # each tusk is a part of its own on the skull: it keeps its shape
            for sg, tn in ((-1, 'tusk_l'), (1, 'tusk_r')):          # through the turn, and the far one goes behind the head
                A.part(tn, 'head', pivot=(sg * a * 0.28, hy + b * 0.5))
                A.on(tn, 'skull', 'attach', phi=sg * 24.0, scale='thin', thin=0.85, vis='side')
                A.add(tn, pen([(sg * a * 0.2, hy + b * 0.5, 6 * k), (sg * a * 0.36, hy + b * 0.52, 8 * k), (sg * a * 0.44, hy + b * 1.0, 5 * k)]), 'paper', name=tn)
                A.add(tn, pen([(sg * a * 0.2, hy + b * 0.44, 0), (sg * a * 0.4, hy + b * 0.44, 0), (sg * a * 0.4, hy + b * 0.62, 0), (sg * a * 0.2, hy + b * 0.62, 0)]),
                      tone(pal, 'paper', -0.12), clip=tn, a=0.6)
        A.add('trunk', pen([(-a * 0.2, hy + b * 0.1, a * 0.14), (a * 0.2, hy + b * 0.1, a * 0.14), (a * 0.16, hy + b * 1.2, a * 0.12), (a * 0.34, hy + b * 1.44, a * 0.07),
                            (a * 0.22, hy + b * 1.62, a * 0.07), (-a * 0.12, hy + b * 1.36, a * 0.12)]), SK, name='trunkshape', skin=True)
        for j in range(4):
            y = hy + b * (0.42 + 0.2 * j)
            A.add('trunk', pen([(-a * 0.15, y, 0), (0, y + 6 * k, None), (a * 0.15, y, 0)], closed=False), SKs, stroke=4 * k, clip='trunkshape')
        A.add('trunk', oval(-a * 0.08, hy + b * 0.3, a * 0.05, b * 0.14), SKl, clip='trunkshape', a=0.35)
        trail.append(('trunk', 0.8, 2.2))
    if S['whiskers'] and not human and mz not in BEAKS + ('trunk', 'wide', 'long', 'disc'):
        for sg in (-1, 1):
            for dx, dy in ((0.42, 0.34), (0.52, 0.46), (0.4, 0.52)):
                A.add('muzzle', oval(sg * a * dx, hy + b * dy, 3.6 * k, 3.6 * k), EIN)
    ny = hy + b * 0.1
    nose = S['nose']
    if nose == 'slab':
        A.add('nosep', pen([(-a * 0.2, ny - 16 * k, 15 * k), (a * 0.22, ny - 18 * k, 15 * k), (a * 0.15, ny + 16 * k, 15 * k), (-a * 0.13, ny + 17 * k, 15 * k)]), NOSE)
        A.add('nosep', oval(-a * 0.08, ny + 3 * k, 6 * k, 4 * k, 20), tone(pal, NOSE, -0.3))
        A.add('nosep', oval(a * 0.1, ny + 2 * k, 6 * k, 4 * k, -20), tone(pal, NOSE, -0.3))
        A.add('nosep', oval(0, ny - 11 * k, 13 * k, 3.4 * k), 'paper', a=0.3)
        A.add('muzzle', pen([(0, ny + 16 * k, 0), (0, my - 6 * k, 0)], closed=False), NOSE, stroke=4 * k)
    elif nose == 'button':
        A.add('nosep', pen([(-18 * k, ny + 6 * k, 9 * k), (18 * k, ny + 6 * k, 9 * k), (0, ny + 30 * k, 8 * k)]), NOSE)
        A.add('nosep', oval(-4 * k, ny + 11 * k, 7 * k, 3 * k), 'paper', a=0.35)
        A.add('muzzle', pen([(0, ny + 28 * k, 0), (0, my - 6 * k, 0)], closed=False), NOSE, stroke=4 * k)
    elif nose == 'horn':
        A.add('nosep', pen([(-a * 0.13, ny + 30 * k, 0), (-a * 0.02, ny - 62 * k, 9 * k), (a * 0.15, ny + 30 * k, 0)]), HORN, name='hornshape')
        A.add('nosep', pen([(-a * 0.2, ny + 4 * k, 0), (a * 0.3, ny + 4 * k, 0), (a * 0.3, ny + 40 * k, 0), (-a * 0.2, ny + 40 * k, 0)]), tone(pal, HORN, -0.16), clip='hornshape', a=0.7)
        A.add('nosep', pen([(a * 0.2, ny + 34 * k, 0), (a * 0.27, ny + 2 * k, 6 * k), (a * 0.36, ny + 34 * k, 0)]), HORN)
        for sg in (-1, 1):
            A.add('muzzle', oval(sg * a * 0.2, my - 26 * k, 5 * k, 6.5 * k, sg * 18), tone(pal, SK2, -0.4))
    elif nose == 'dots':
        for sg in (-1, 1):
            A.add('muzzle', oval(sg * 13 * k, ny + 14 * k, 5 * k, 6.5 * k, sg * 18), tone(pal, SK, -0.4))
    elif nose == 'human':
        A.add('nosetip', squircle(0, ny + 16 * k, 15 * k, 13 * k), SK, skin='only')
        A.add('nosep', pen([(-9 * k, ny + 22 * k, 0), (0, ny + 30 * k, None), (10 * k, ny + 21 * k, 0)], closed=False), SKs, stroke=5 * k)
        A.add('nosep', oval(0, ny + 16 * k, 9 * k, 6 * k), SKl, a=0.5)
    mw = a * (0.5 if not human else 0.4) * (0.6 if mz in BEAKS else 1.0)
    if mz != 'trunk':
        mouth(A, 'muzzle', 0, my, mw, teeth=S['teeth'] if S['teeth'] != 'tusks' else None, drop=0.9 if human else 1.0)

    side_ = dict(pointed=dict(top=(1.0, 0.5), bot=(1.0, 0.6)), beak=dict(top=(1.0, 0.25), bot=(1.0, 0.2)), hook=dict(top=(1.0, 0.6), bot=(1.0, 0.1), drop=0.45),
                 bill=dict(top=(0.75, 0.45), bot=(0.8, 0.5)), long=dict(top=(0.9, 0.62), bot=(1.0, 0.8)), slab=dict(top=(1.0, 0.82), bot=(1.0, 0.9)),
                 round=dict(top=(1.0, 0.8), bot=(1.0, 0.85)), wide=dict(top=(0.95, 0.9), bot=(1.0, 0.9))).get(mz_)
    if side_ and 'muzzle' in A.names:                              # each kind of snout has its PROFILE: it tapers, hooks or stays flat
        ys_ = A.names['muzzle']['shape'].pts[:, 1]
        for pn_ in ('muzzle', 'nosep', 'trunk'):
            A.parts[pn_]['on'].update(side=side_, cy=float(ys_.min() + ys_.max()) / 2, hh=float(ys_.max() - ys_.min()) / 2)

    # ---- eyes and brows
    ey = hy + b * S['eye_y']
    rx = S['eye'] * k
    ry = rx * S['eye_tall']
    gap = S['eye_gap'] * k / 2
    rnd = S['eyes'] == 'round'
    u = S['uneven']
    eye(A, 'l', -gap - 2 * k, ey + 3 * k, rx / math.sqrt(u), ry / math.sqrt(u), SK, socket=None if human else SKs, lash=NOSE if not human else LINE,
        shade=SK2s, round_=rnd, iris=S['iris'])
    eye(A, 'r', gap + 2 * k, ey - 3 * k, rx * math.sqrt(u), ry * math.sqrt(u), SK, socket=None if human else SKs, lash=NOSE if not human else LINE,
        shade=SK2s, round_=rnd, iris=S['iris'])
    if S['lashes']:
        for sg, nm, rr in ((-1, 'l', 1 / math.sqrt(u)), (1, 'r', math.sqrt(u))):
            cx, cy = sg * (gap + 2 * k), ey - sg * 3 * k
            for j in range(2):
                x0 = cx + sg * rx * rr * (0.78 + 0.2 * j)
                y0 = cy - ry * rr * (0.72 - 0.34 * j)
                A.add('eye_' + nm, pen([(x0, y0, 0), (x0 + sg * 13 * k, y0 - (11 - 6 * j) * k, 0)], closed=False), LINE, stroke=4 * k)
    by = ey - ry * math.sqrt(u) - 16 * k
    A.part('brow_l', 'head', pivot=(-gap, by))
    A.part('brow_r', 'head', pivot=(gap, by - 6 * k))
    if S['brows'] != 'none':
        bc = HRs if (human and HR != SK) else NOSE
        t_ = 7 * k if S['brows'] == 'slab' else 4.5 * k
        A.add('brow_l', pen([(-gap - rx * 0.9, by - t_ + 2 * k, t_), (-gap + rx * 0.7, by - t_, t_), (-gap + rx * 0.7, by + t_, t_), (-gap - rx * 0.9, by + t_ + 2 * k, t_)]), bc)
        A.add('brow_r', pen([(gap - rx * 0.7, by - 6 * k - t_, t_), (gap + rx * 1.0, by - 4 * k - t_, t_), (gap + rx * 1.0, by - 4 * k + t_, t_), (gap - rx * 0.7, by - 6 * k + t_, t_)]), bc)

    if ears in ('side', 'floppy', 'round', 'big'):
        for sg, nm in ((-1, 'ear_l'), (1, 'ear_r')):
            ear_shapes(sg, nm, True)

    # ---- hair in front, hats, glasses
    if hair in FULL_HAIR:
        fy = hy - b * (0.42 if hair != 'spiky' else 0.5)
        vs = [(-a * 1.3, hy - b * 1.4, 0), (a * 1.3, hy - b * 1.4, 0), (a * 1.3, fy + 10 * k, 0)]
        n = 5
        for i in range(n):                                          # a soft scalloped fringe
            x = a * (0.9 - 1.8 * i / (n - 1))
            vs.append((x, fy - (26 if i % 2 else 0) * k - (10 * k if hair == 'spiky' else 0), (18 if hair != 'spiky' else 4) * k))
        vs.append((-a * 1.3, fy + 10 * k, 0))
        A.add('hair', pen([(-a * 1.3, hy - b * 1.4, 0), (a * 1.3, hy - b * 1.4, 0), (a * 1.3, fy - 34 * k, 0), (-a * 1.3, fy - 34 * k, 0)]), HR, clip='head',
              on='outline')
        A.add('hair', pen([(-a * 1.3, hy - b * 1.4, 0), (a * 1.3, hy - b * 1.4, 0), (a * 1.3, hy + b * (0.5 if hair not in ('bob', 'long') else 1.3), 0), (-a * 1.3, hy + b * (0.5 if hair not in ('bob', 'long') else 1.3), 0)]), HR, clip='head', on='back')
        A.add('hair', pen(vs), HR, clip='head', name='fringe')
        A.add('hair', T([(-a * 0.7, -b * 0.96), (-a * 0.1, -b * 1.0), (-a * 0.24, -b * 0.74), (-a * 0.66, -b * 0.66)], 0, hy), HRl, clip=('fringe', 'head'), a=0.5)
        for dx in (0.2, 0.44):
            A.add('hair', pen([(a * dx, hy - b * 0.94, 0), (a * (dx + 0.06), hy - b * 0.66, None), (a * (dx + 0.02), fy - 8 * k, 0)], closed=False), HRs,
                  stroke=3.5 * k, clip=('fringe', 'head'))
    if hair == 'spiky':
        for i in range(5):
            x = (-0.72 + i * 0.36) * a
            A.add('hair', pen([(x - a * 0.06, hy - b * 0.92, 0), (x + (i - 2) * a * 0.05, hy - b * (1.2 + 0.1 * (i % 2)), 0)], closed=False), HRl, stroke=4 * k, a=0.6)
    if hair == 'bun':
        A.add('hair', oval(-a * 0.1, hy - b * 1.4, a * 0.14, a * 0.07, -20), HRl, a=0.5, on='outline')
        A.add('hair', pen([(-a * 0.3, hy - b * 1.06, 0), (0, hy - b * 1.0, None), (a * 0.3, hy - b * 1.06, 0)], closed=False), ACC, stroke=7 * k, on='outline')
    if hair == 'curly':
        for i in range(4):
            A.add('hair', oval(a * (-0.6 + i * 0.4), hy - b * (0.92 - 0.06 * (i % 2)), a * 0.1, a * 0.05, -20), HRl, a=0.45, clip='head')
    if hair == 'puffs':
        for sg, nm in ((-1, 'puff_l'), (1, 'puff_r')):
            cx, cy = sg * a * 1.08, hy - b * 0.78
            A.add(nm, oval(cx - a * 0.1, cy - a * 0.14, a * 0.16, a * 0.09, -30), HRl, a=0.55)
            A.add(nm, squircle(sg * a * 0.84, hy - b * 0.58, 11 * k, 16 * k, sg * 30), ACC)
            A.add(nm, pen([(cx - a * 0.2, cy + a * 0.16), (cx, cy + a * 0.26), (cx + a * 0.2, cy + a * 0.14)], closed=False), HRs, stroke=3.5 * k)
    if 'cap' in acc:
        ty = hy - b * 0.6
        A.add('hat', pen([(-a * 0.9, ty, 0), (-a * 0.84, ty - b * 0.74, a * 0.66), (a * 0.84, ty - b * 0.74, a * 0.66), (a * 0.9, ty, 0)]), CL2, name='capdome')
        shade(A, 'hat', 'capdome', CL2s, -a, a, ty - b * 0.2, b * 0.24, a=0.6)
        A.add('hat', pen([(-a * 0.78, ty - 12 * k, 12 * k), (a * 0.78, ty - 12 * k, 12 * k), (a * 0.74, ty + 13 * k, 13 * k), (-a * 0.74, ty + 13 * k, 13 * k)]), ACC,
              on=dict(surf='skull', mode='attach', at=0.0, phi=0, scale='round', r=a * 0.78, deep=0.75, sub='outline', vis='side'))
        A.add('hat', oval(0, ty - b * 0.7, 10 * k, 7 * k), ACC)
        A.add('hat', pen([(0, ty - b * 0.66, 0), (a * 0.1, ty - 10 * k, 0)], closed=False), CL2s, stroke=3 * k)
    if 'beanie' in acc:
        ty = hy - b * 0.56
        A.add('hat', pen([(-a * 0.92, ty, 0), (-a * 0.8, ty - b * 0.84, a * 0.7), (a * 0.8, ty - b * 0.84, a * 0.7), (a * 0.92, ty, 0)]), CL, name='beanie')
        for i in range(5):
            x = (-0.6 + i * 0.3) * a
            A.add('hat', pen([(x, ty - b * 0.84, 0), (x * 1.16, ty, 0)], closed=False), CLs, stroke=4 * k, clip='beanie')
        A.add('hat', pen([(-a * 0.98, ty - 26 * k, 12 * k), (a * 0.98, ty - 26 * k, 12 * k), (a * 0.98, ty + 10 * k, 12 * k), (-a * 0.98, ty + 10 * k, 12 * k)]), ACC)
        A.add('pom', squircle(0, ty - b * 0.9, 26 * k, 25 * k), 'paper')
        A.add('pom', oval(-6 * k, ty - b * 0.9 - 8 * k, 9 * k, 6 * k), ACC, a=0.25)
        trail.append(('pom', 1.3, 4.0))
    if 'antlers' in acc:
        for sg in (-1, 1):
            x0 = sg * a * 0.46
            y0_ = hy - b * 0.86
            A.add('hat', pen([(x0, y0_, 0), (x0 + sg * a * 0.2, y0_ - b * 0.5, None), (x0 + sg * a * 0.5, y0_ - b * 0.86, 0)], closed=False), HORN, stroke=13 * k)
            A.add('hat', pen([(x0 + sg * a * 0.12, y0_ - b * 0.34, 0), (x0 - sg * a * 0.06, y0_ - b * 0.74, 0)], closed=False), HORN, stroke=11 * k)
            A.add('hat', pen([(x0 + sg * a * 0.3, y0_ - b * 0.62, 0), (x0 + sg * a * 0.56, y0_ - b * 0.5, 0)], closed=False), HORN, stroke=10 * k)
            A.add('hat', pen([(x0 + sg * a * 0.02, y0_ - 6 * k, 0), (x0 + sg * a * 0.14, y0_ - b * 0.34, 0)], closed=False), tone(pal, HORN, -0.16), stroke=4 * k, a=0.6)
    if 'horns' in acc:                                             # two short knobbed horns (a giraffe)
        for sg in (-1, 1):
            x0 = sg * a * 0.3
            y0_ = hy - b * 0.9
            A.add('hat', pen([(x0, y0_ + 10 * k, 0), (x0 + sg * 6 * k, y0_ - 50 * k, 0)], closed=False), SK, stroke=16 * k)
            A.add('hat', squircle(x0 + sg * 7 * k, y0_ - 56 * k, 14 * k, 13 * k), tone(pal, SK, -0.42))
            A.add('hat', oval(x0 + sg * 4 * k, y0_ - 60 * k, 5 * k, 3 * k), 'paper', a=0.3)
    if 'antennae' in acc:                                          # two feelers with a knob (an insect, a snail)
        for sg in (-1, 1):
            x0 = sg * a * 0.3
            y0_ = hy - b * 0.9
            A.add('hat', pen([(x0, y0_ + 10 * k, 0), (x0 + sg * a * 0.08, y0_ - b * 0.4, None), (x0 + sg * a * 0.3, y0_ - b * 0.62, 0)], closed=False), LINE, stroke=6 * k)
            A.add('hat', oval(x0 + sg * a * 0.3, y0_ - b * 0.62, 11 * k, 11 * k), LINE)
            A.add('hat', oval(x0 + sg * a * 0.3 - 3 * k, y0_ - b * 0.62 - 4 * k, 4 * k, 3 * k), 'paper', a=0.35)
            A.add('hat', oval(x0, y0_ + 8 * k, 9 * k, 6 * k), LINE, a=0.8)
            A.add('hat', oval(x0 + sg * a * 0.07, y0_ - b * 0.36, 5 * k, 5 * k), LINE)
    if 'crown' in acc:
        ty = hy - b * 0.9
        A.add('hat', pen([(-a * 0.44, ty + 6 * k, 4 * k), (-a * 0.5, ty - 70 * k, 3 * k), (-a * 0.22, ty - 34 * k, 2 * k), (0, ty - 84 * k, 3 * k), (a * 0.22, ty - 34 * k, 2 * k),
                          (a * 0.5, ty - 70 * k, 3 * k), (a * 0.44, ty + 6 * k, 4 * k)]), ACC, name='crown')
        shade(A, 'hat', 'crown', tone(pal, ACC, -0.18), -a, a, ty - 14 * k, 24 * k, a=0.9, sag=0.0)
        for i in (-1, 0, 1):
            A.add('hat', oval(i * a * 0.22, ty - 12 * k, 7 * k, 7 * k), CL)
        for x, y in ((-a * 0.5, -70), (0, -84), (a * 0.5, -70)):
            A.add('hat', oval(x, ty + y * k, 7 * k, 7 * k), 'paper')
    if 'flower' in acc:
        fx, fy = a * 0.62, hy - b * 0.84
        for i in range(5):
            an = math.radians(i * 72 - 90)
            A.add('hat', oval(fx + 17 * k * math.cos(an), fy + 17 * k * math.sin(an), 13 * k, 13 * k), 'paper')
        A.add('hat', oval(fx, fy, 10 * k, 10 * k), ACC)
    if 'glasses' in acc:
        for sg, nm, rr in ((-1, 'l', 1 / math.sqrt(u)), (1, 'r', math.sqrt(u))):
            cx, cy = sg * (gap + 2 * k), ey - sg * 3 * k
            A.add('eye_' + nm, pen([(cx - rx * rr * 0.9, cy - ry * rr, 0), (cx - rx * rr * 0.3, cy - ry * rr, 0), (cx - rx * rr * 0.9, cy + ry * rr * 0.2, 0),
                                    (cx - rx * rr * 1.5, cy + ry * rr * 0.2, 0)]), 'paper', clip='white_' + nm, a=0.35)
            A.add('eye_' + nm, squircle(cx, cy, rx * rr + 6 * k, ry * rr + 6 * k), LINE, stroke=7 * k)
            A.add('head', pen([(sg * (gap + rx * rr + 8 * k), cy - 6 * k, 0), (sg * a * 0.98, cy - 20 * k, 0)], closed=False), LINE, stroke=6 * k)
        A.add('head', pen([(-gap + rx / math.sqrt(u) + 8 * k, ey - 6 * k, 0), (0, ey - 16 * k, None), (gap - rx * math.sqrt(u) - 4 * k, ey - 10 * k, 0)], closed=False),
              LINE, stroke=7 * k)

    # ---- arms last
    L = S['arm'] * k
    aw = S['arm_w'] * k
    sleeve = (CL, 0.42) if ('tee' in clothes or 'dress' in clothes or 'overalls' in clothes) else None
    tw = {'wedge': 0.76, 'pear': 0.6, 'box': 0.92, 'bean': 0.84, 'tee': 1.0}[S['body']] * bw
    holds = {}
    wings = S['arms'] == 'wings'                                   # a bird: the arms are wings, broad at the shoulder, pointed at the tip
    if wings:
        LIMB = C['wing'] or tone(pal, SK, -0.16)
        sleeve = (tone(pal, LIMB, 0.14), 0.5)
    for sg, nm, hn in ((-1, 'arm_l', 'hand_l'), (1, 'arm_r', 'hand_r')):
        root = (sg * bw * 0.84, yt + bh * 0.34) if wings else (sg * (tw - aw * 0.5), yt + bh * 0.24)   # a folded wing lies on the SIDE of the body
        A.limb(nm, 'body', root, hn, L * 0.52, L * 0.48, (aw * 2.3, aw * 2.0, aw * 0.5) if wings else (aw * 1.1, aw, aw * 0.86), LIMB, bend=float(sg), rest=(sg * L * 0.2, L * 0.94) if wings else (sg * L * 0.3, L * 0.9),
               shade=tone(pal, LIMB, -0.13), skin=(True if LIMB == SK else None) if S['arms'] else None, sleeve=sleeve, ghost=not S['arms'],
               on=dict(surf='torso', mode='attach', phi=sg * 78.0, out=abs(root[0]) / (bw * math.sin(math.radians(78.0)))))   # shoulders are on the SIDES of a body
        A.part(hn, 'body', pivot=(0, 0))
        A.on(hn, None)
        if wings:                                                  # the long feathers at the tip of a wing ride its tip
            for i in range(4):
                A.add(hn, oval((i - 1.5) * aw * 0.42 * -sg, aw * (0.2 + 0.16 * abs(i - 1.5)), aw * 0.3, aw * 0.62, (i - 1.5) * 12 * -sg), tone(pal, LIMB, -0.12 - 0.04 * i))
        elif not S['arms']:                                        # no arms (a snake, a snail): the hands stay as places, nothing is drawn
            pass
        elif S['hands'] == 'paw':
            hand(A, hn, 'body', LIMB, sx=-sg, size=aw / 22, kind='paw', pad=tone(pal, LIMB, -0.36), pad_light=tone(pal, LIMB, -0.22), line=tone(pal, LIMB, -0.13),
                 skin=LIMB == SK)
        else:
            hand(A, hn, 'body', LIMB, sx=-sg, size=aw / 22, kind=S['hands'], line=tone(pal, LIMB, -0.13), skin=LIMB == SK)
        holds[nm] = ('body', (root[0] + sg * L * (0.2 if wings else 0.34), root[1] + L * (0.92 if wings else 0.88)))
    if S['rear'] == 'none':                                        # (on a long body the wings and the house stay behind it: its outline is
                                                                   # too broken for a part to come in over its edge)
        on_back(True, '_near')                                         # what is on the back is in FRONT when the back faces the lens
    ch = Character(S['name'], A, trail=trail, holds=holds, face=face,
                   rest=dict({'hand_l': dict(rot=8), 'hand_r': dict(rot=-8)}, **({'yaw': float(S['yaw'])} if S['yaw'] else {})))
    ch.spec = S
    ch.hover = float(Lg) if S['feet'] == 'dangle' else 0.0         # how high it flies over its shadow
    return ch


VEHICLE = dict(name='car', scale=1.0, kind='car', length=520, width=290, height=150, cabin_w=300, cabin_h=150, cabin_x=-20, wheel=58,
               eye=44, eye_tall=1.2, eye_gap=116, uneven=1.14, extras=('antenna', 'rack'), yaw=40)


def vehicle(spec, pal):
    """a Character that rolls, from a spec (see VEHICLE): a car, truck or bus drawn as a box (a side, a nose, a
    tail) so `yaw` shows it from any side; the eyes are the windscreen, the mouth is the grille, the wheels turn,
    the body rocks and bends on its springs. It stands at a three-quarter view (`yaw` in the spec)."""
    S = dict(VEHICLE, **spec)
    C = dict(skin='accent', cloth='paper', accent='paper', glass=None, tyre='ink', line='ink')
    C.update(S.get('colors', {}))
    k = S['scale']
    SK = C['skin']
    SKs, SKl, SKd = tone(pal, SK, -0.14), tone(pal, SK, 0.24), tone(pal, SK, -0.3)
    ACC, ACCs = C['accent'], tone(pal, C['accent'], -0.16)
    GL = C['glass'] or tone(pal, SK, 0.7)
    GLs = tone(pal, GL, -0.12)
    TY = C['tyre']
    TYl, RIM = tone(pal, TY, 0.2), tone(pal, TY, 0.78)
    RIMs = tone(pal, TY, 0.6)
    RED = (0.92, 0.3, 0.3)
    kind = S['kind']
    hl, hw = S['length'] * k / 2, S['width'] * k / 2
    r = S['wheel'] * k
    y0 = -r * 0.62                                                 # the body's underside
    y1 = y0 - S['height'] * k                                      # its shoulder
    cw, chh = S['cabin_w'] * k / 2, S['cabin_h'] * k
    cx = S['cabin_x'] * k
    if kind == 'bus':
        cw, cx = hl * 0.94, 0.0
    if kind == 'truck':
        cx = hl - cw - 26 * k
    yc = y1 - chh                                                  # the roof
    hc = hw * 0.9                                                  # the cabin's half-width
    wx = [-hl * 0.6, hl * 0.6] if kind != 'bus' else [-hl * 0.64, hl * 0.64]
    A = Art()
    A.box('car', hl, hw)
    A.box('cab', cw, hc, nose=cx + cw * 0.9, tail=cx - cw * 0.94)
    A.part('root')
    A.part('shadow', 'root')
    A.part('body', 'root', pivot=(0, y0))
    A.bend('body', (0, y0), (0, yc))
    A.on('body', 'car', 'side')
    A.part('load', 'body', pivot=(-hl * 0.5, y1))
    A.part('cabin', 'body', pivot=(cx, y1 + 10 * k))
    A.on('cabin', 'cab', 'side')
    A.part('aerial', 'cabin', pivot=(cx - cw * 0.7, yc + 6 * k))
    A.part('rack', 'cabin', pivot=(cx, yc))
    A.part('back', 'body', pivot=(0, y1))                          # what is seen from behind
    A.on('back', 'car', 'tail')
    A.part('backcab', 'back', pivot=(0, y1))
    A.on('backcab', 'cab', 'tail')
    A.part('nose', 'body', pivot=(0, y1))                          # the front of the body
    A.on('nose', 'car', 'nose')
    A.part('muzzle', 'nose', pivot=(0, (y0 + y1) / 2))
    A.part('cheeks', 'nose', pivot=(0, y1 + 30 * k))
    A.part('head', 'body', pivot=(0, y1 + 10 * k))                 # the front of the cabin: the windscreen
    A.on('head', 'cab', 'nose')
    A.part('rackf', 'head', pivot=(0, yc))
    for i, x in enumerate(wx):
        A.part('wheel_' + 'lr'[i], 'root', pivot=(x, -r))
        A.on('wheel_' + 'lr'[i], 'car', 'side')
    A.part('tyres', 'root', pivot=(0, -r))
    A.on('tyres', 'car', 'nose')
    A.part('tyres_b', 'root', pivot=(0, -r))
    A.on('tyres_b', 'car', 'tail')
    trail = []
    A.add('shadow', oval(0, 3 * k, hl * 1.0, 13 * k), 'shadow', a=0.16)
    extras = tuple(S['extras'])

    # ---- behind everything: the tyres seen from the front and from behind, the exhaust, the aerial, the load
    for part in ('tyres', 'tyres_b'):
        for sg in (-1, 1):
            A.add(part, pen([(sg * hw * 0.92 - 24 * k, -r * 1.7, 12 * k), (sg * hw * 0.92 + 24 * k, -r * 1.7, 12 * k), (sg * hw * 0.92 + 24 * k, 0, 12 * k),
                             (sg * hw * 0.92 - 24 * k, 0, 12 * k)]), TY)
            for j in range(3):
                A.add(part, pen([(sg * hw * 0.92 - 18 * k, -r * (0.3 + 0.36 * j), 0), (sg * hw * 0.92 + 18 * k, -r * (0.3 + 0.36 * j), 0)], closed=False), TYl, stroke=4 * k)
    A.add('body', pen([(-hl - 22 * k, y0 - 26 * k, 5 * k), (-hl + 20 * k, y0 - 26 * k, 0), (-hl + 20 * k, y0 - 10 * k, 0), (-hl - 22 * k, y0 - 10 * k, 5 * k)]), RIMs)
    A.add('body', oval(-hl - 20 * k, y0 - 18 * k, 4 * k, 7 * k), TY)
    if 'antenna' in extras:
        ax = cx - cw * 0.7
        A.add('aerial', pen([(ax, yc + 10 * k, 0), (ax - 14 * k, yc - 84 * k, 0)], closed=False), TYl, stroke=4 * k)
        A.add('aerial', oval(ax - 14 * k, yc - 88 * k, 9 * k, 9 * k), ACC)
        A.add('aerial', oval(ax - 17 * k, yc - 91 * k, 3 * k, 3 * k), 'paper', a=0.7)
        trail.append(('aerial', 1.6, 3.4))

    def luggage(part, c0, half):
        """a case and a bag on the roof bars, c0 = the middle, half = the half-width of the roof seen from there"""
        A.add(part, pen([(c0 - half * 0.5, yc - 12 * k, 0), (c0 + half * 0.5, yc - 12 * k, 0)], closed=False), TYl, stroke=5 * k)
        for sg in (-1, 1):
            A.add(part, pen([(c0 + sg * half * 0.42, yc - 12 * k, 0), (c0 + sg * half * 0.42, yc + 8 * k, 0)], closed=False), TYl, stroke=5 * k)
        nm = 'case_' + part
        A.add(part, pen([(c0 - half * 0.4, yc - 62 * k, 9 * k), (c0 + half * 0.06, yc - 62 * k, 9 * k), (c0 + half * 0.06, yc - 14 * k, 6 * k), (c0 - half * 0.4, yc - 14 * k, 6 * k)]),
              ACC, name=nm)
        shade(A, part, nm, ACCs, c0 - half, c0 + half, yc - 30 * k, 20 * k, a=0.8, sag=0.0)
        for f in (0.26, 0.08):
            A.add(part, pen([(c0 - half * f, yc - 62 * k, 0), (c0 - half * f, yc - 14 * k, 0)], closed=False), SKd, stroke=4 * k, clip=nm)
        A.add(part, squircle(c0 + half * 0.26, yc - 34 * k, 28 * k, 22 * k), SKd, name='bag_' + part)
        A.add(part, oval(c0 + half * 0.2, yc - 44 * k, 10 * k, 5 * k, -16), 'paper', a=0.25)
        A.add(part, pen([(c0 + half * 0.12, yc - 34 * k, 0), (c0 + half * 0.4, yc - 34 * k, 0)], closed=False), ACC, stroke=4 * k, clip='bag_' + part)
    if 'rack' in extras:
        luggage('rack', cx, cw)
        trail.append(('rack', 0.25, 3.0))
    if kind == 'truck':                                            # a load in the bed, behind its wall
        bx0, bx1 = -hl + 30 * k, cx - cw - 16 * k
        for i, (f, hgt, col) in enumerate(((0.06, 70, ACC), (0.4, 96, GL), (0.72, 60, ACCs))):
            x = bx0 + (bx1 - bx0) * f
            w_ = (bx1 - bx0) * 0.3
            A.add('load', pen([(x, y1 - hgt * k, 7 * k), (x + w_, y1 - hgt * k, 7 * k), (x + w_, y1 + 20 * k, 0), (x, y1 + 20 * k, 0)]), col, name=f'box{i}')
            A.add('load', pen([(x, y1 - hgt * k * 0.5, 0), (x + w_, y1 - hgt * k * 0.5, 0)], closed=False), SKd, stroke=4 * k, clip=f'box{i}', a=0.6)
            A.add('load', oval(x + w_ * 0.3, y1 - hgt * k + 10 * k, w_ * 0.2, 4 * k), 'paper', a=0.3)
        trail.append(('load', 0.3, 2.6))

    # ---- the one skin: side, nose and tail of the body and of the cabin are one outline
    A.skin(SK, 30 * k)
    nose_r = 54 * k if kind != 'bus' else 30 * k
    A.add('body', pen([(-hl, y0, 20 * k), (hl, y0, 24 * k), (hl, y1 + 16 * k, nose_r), (hl - 60 * k, y1, 30 * k), (-hl, y1, 34 * k)]), SK, name='body', skin='only',
          keys={'breath': pen([(-hl - 3 * k, y0, 20 * k), (hl + 3 * k, y0, 24 * k), (hl + 3 * k, y1 + 13 * k, nose_r), (hl - 60 * k, y1 - 4 * k, 30 * k), (-hl - 3 * k, y1 - 4 * k, 34 * k)])})
    A.add('cabin', pen([(cx - cw, y1 + 30 * k, 0), (cx + cw, y1 + 30 * k, 0), (cx + cw * 0.84, yc, 26 * k), (cx - cw * 0.9, yc, cw * 0.36)]), SK, name='cabin', skin='only')
    for part, nm in (('nose', 'front'), ('back', 'rearbody')):
        A.add(part, pen([(-hw, y0, 22 * k), (hw, y0, 22 * k), (hw, y1 + 10 * k, 30 * k), (-hw, y1 + 10 * k, 30 * k)]), SK, name=nm, skin='only')
    for part, nm in (('head', 'head'), ('backcab', 'rearcab')):
        A.add(part, pen([(-hc, y1 + 30 * k, 0), (hc, y1 + 30 * k, 0), (hc * 0.9, yc, hc * 0.2), (-hc * 0.9, yc, hc * 0.2)]), SK, name=nm, skin='only')

    # ---- the side
    A.add('cabin', pen([(cx - cw * 0.8, yc + 8 * k), (cx - cw * 0.1, yc + 6 * k), (cx - cw * 0.3, yc + 40 * k), (cx - cw * 0.76, yc + 46 * k)]), SKl, clip='cabin', a=0.3)
    shade(A, 'body', 'body', SKs, -hl * 1.2, hl * 1.2, y0 - S['height'] * k * 0.34, S['height'] * k * 0.5, a=0.5, sag=0.12)
    A.add('body', pen([(-hl * 0.9, y1 + 10 * k, 5 * k), (hl * 0.7, y1 + 10 * k, 5 * k), (hl * 0.7, y1 + 20 * k, 5 * k), (-hl * 0.9, y1 + 20 * k, 5 * k)]), SKl, clip='body', a=0.4)
    sy = y0 - S['height'] * k * 0.5                                # a stripe along the side, round the nose and the tail
    for part, clip, big in (('body', 'body', hl * 1.1), ('nose', 'front', hw * 1.1), ('back', 'rearbody', hw * 1.1)):
        A.add(part, pen([(-big, sy - 9 * k, 0), (big, sy - 9 * k, 0), (big, sy + 9 * k, 0), (-big, sy + 9 * k, 0)]), ACC, clip=clip, a=0.95)
        A.add(part, pen([(-big, sy + 15 * k, 0), (big, sy + 15 * k, 0)], closed=False), ACCs, stroke=3 * k, clip=clip)
    for x in wx:                                                   # the wheel arches, cut out of the side
        A.add('body', oval(x, -r, r * 1.2, r * 1.2), SKd, clip='body')
        A.add('body', pen([(x - r * 1.28, y0 + 2 * k, 0), (x - r * 1.28, -r, None), (x, -r * 2.28, None), (x + r * 1.28, -r, None), (x + r * 1.28, y0 + 2 * k, 0)], closed=False),
              SKs, stroke=5 * k, clip='body')
    A.add('body', pen([(hl - 16 * k, y0 - 30 * k, 8 * k), (hl + 10 * k, y0 - 30 * k, 8 * k), (hl + 10 * k, y0 - 4 * k, 8 * k), (hl - 30 * k, y0 - 4 * k, 8 * k)]), RIMs)
    A.add('body', pen([(-hl - 14 * k, y0 - 30 * k, 8 * k), (-hl + 22 * k, y0 - 30 * k, 8 * k), (-hl + 30 * k, y0 - 4 * k, 8 * k), (-hl - 14 * k, y0 - 4 * k, 8 * k)]), RIMs)
    A.add('body', squircle(hl - 22 * k, y1 + 44 * k, 14 * k, 17 * k), 'paper', clip='body')
    A.add('body', squircle(-hl + 12 * k, y1 + 40 * k, 12 * k, 17 * k), RED, clip='body')
    if kind != 'bus':
        dx0, dx1 = cx - cw * 0.16, cx + cw * 0.7
        A.add('body', pen([(dx0, y1 + 28 * k, 0), (dx0, y0 - 14 * k, 12 * k), (dx1, y0 - 14 * k, 12 * k), (dx1, y1 + 28 * k, 0)], closed=False), SKs, stroke=4 * k, clip='body')
        A.add('body', pen([(dx0 + 16 * k, sy - 26 * k, 4 * k), (dx0 + 46 * k, sy - 26 * k, 4 * k), (dx0 + 46 * k, sy - 18 * k, 4 * k), (dx0 + 16 * k, sy - 18 * k, 4 * k)]), SKd, clip='body')
    n_win = 2 if kind != 'bus' else 5                              # side windows
    for i in range(n_win):
        x0_ = cx - cw * 0.78 + i * cw * 1.56 / n_win
        x1_ = x0_ + cw * 1.56 / n_win - 14 * k
        A.add('cabin', pen([(x0_, yc + 22 * k, 12 * k), (x1_, yc + 22 * k, 12 * k), (x1_ + (6 * k if i == n_win - 1 else 0), y1 + 4 * k, 8 * k), (x0_, y1 + 4 * k, 8 * k)]),
              GL, clip='cabin', name=f'win{i}')
        A.add('cabin', pen([(x0_ + 12 * k, yc + 10 * k, 0), (x0_ + 36 * k, yc + 10 * k, 0), (x0_ + 10 * k, y1 + 10 * k, 0), (x0_ - 14 * k, y1 + 10 * k, 0)]), 'paper', clip=f'win{i}', a=0.45)
    A.add('cabin', pen([(cx - cw * 0.7, yc + 6 * k, 0), (cx + cw * 0.62, yc + 6 * k, 0)], closed=False), SKl, stroke=4 * k, clip='cabin', a=0.6)
    for i in range(3):                                             # bolts along the sill
        A.add('body', oval(-hl * 0.3 + i * hl * 0.3, y0 - 8 * k, 3.4 * k, 3.4 * k), SKd, clip='body')

    # ---- the tail
    shade(A, 'back', 'rearbody', SKs, -hw * 1.2, hw * 1.2, y0 - S['height'] * k * 0.34, S['height'] * k * 0.5, a=0.5, sag=0.12)
    A.add('back', pen([(-hw - 8 * k, y0 - 30 * k, 8 * k), (hw + 8 * k, y0 - 30 * k, 8 * k), (hw + 8 * k, y0 - 4 * k, 8 * k), (-hw - 8 * k, y0 - 4 * k, 8 * k)]), RIMs)
    for sg in (-1, 1):
        A.add('back', squircle(sg * hw * 0.72, y1 + 42 * k, 24 * k, 16 * k), RED, clip='rearbody')
        A.add('back', oval(sg * hw * 0.72 - 6 * k, y1 + 37 * k, 8 * k, 4 * k), 'paper', clip='rearbody', a=0.4)
    A.add('back', pen([(-34 * k, sy + 24 * k, 4 * k), (34 * k, sy + 24 * k, 4 * k), (34 * k, sy + 50 * k, 4 * k), (-34 * k, sy + 50 * k, 4 * k)]), 'paper', clip='rearbody')
    A.add('back', pen([(-20 * k, sy + 37 * k, 0), (20 * k, sy + 37 * k, 0)], closed=False), SKd, stroke=5 * k, clip='rearbody')
    A.add('backcab', pen([(-hc * 0.74, yc + 22 * k, 14 * k), (hc * 0.74, yc + 22 * k, 14 * k), (hc * 0.82, y1 + 6 * k, 8 * k), (-hc * 0.82, y1 + 6 * k, 8 * k)]), GL, clip='rearcab', name='rearwin')
    A.add('backcab', pen([(-hc * 0.5, yc + 10 * k, 0), (-hc * 0.2, yc + 10 * k, 0), (-hc * 0.5, y1 + 10 * k, 0), (-hc * 0.8, y1 + 10 * k, 0)]), 'paper', clip='rearwin', a=0.45)

    # ---- the nose: bumper, lamps, the grille that is the mouth
    shade(A, 'nose', 'front', SKs, -hw * 1.2, hw * 1.2, y0 - S['height'] * k * 0.34, S['height'] * k * 0.5, a=0.5, sag=0.12)
    A.add('nose', pen([(-hw * 0.9, y1 + 14 * k, 5 * k), (hw * 0.9, y1 + 14 * k, 5 * k), (hw * 0.9, y1 + 22 * k, 5 * k), (-hw * 0.9, y1 + 22 * k, 5 * k)]), SKl, clip='front', a=0.4)
    A.add('nose', pen([(-hw - 8 * k, y0 - 30 * k, 8 * k), (hw + 8 * k, y0 - 30 * k, 8 * k), (hw + 8 * k, y0 - 4 * k, 8 * k), (-hw - 8 * k, y0 - 4 * k, 8 * k)]), RIMs)
    A.add('nose', pen([(-hw * 0.9, y0 - 24 * k, 0), (hw * 0.9, y0 - 24 * k, 0)], closed=False), 'paper', stroke=3 * k, a=0.6)
    for sg in (-1, 1):
        hx = sg * hw * 0.72
        A.add('nose', squircle(hx, y1 + 46 * k, 27 * k, 23 * k), RIMs, clip='front')
        A.add('nose', squircle(hx, y1 + 46 * k, 20 * k, 17 * k), 'paper')
        A.add('nose', oval(hx - 6 * k, y1 + 40 * k, 6 * k, 4 * k, -20), ACC, a=0.7)
        A.add('cheeks', oval(sg * hw * 0.42, y1 + 64 * k, 17 * k, 10 * k), (1.0, 0.52, 0.48), clip='front', a=0.5)
    mouth(A, 'muzzle', 0, y1 + 52 * k, 100 * k, teeth='row', drop=0.8)

    # ---- the windscreen: the glass, and the eyes that fill it
    A.add('head', pen([(-hc * 0.78, yc + 20 * k, 16 * k), (hc * 0.78, yc + 20 * k, 16 * k), (hc * 0.86, y1 + 8 * k, 10 * k), (-hc * 0.86, y1 + 8 * k, 10 * k)]), GL, clip='head', name='screen')
    shade(A, 'head', 'screen', GLs, -hc, hc, y1 - chh * 0.2, chh * 0.3, a=0.6, sag=0.2)
    A.add('head', pen([(-hc * 0.7, yc + 8 * k, 0), (hc * 0.64, yc + 8 * k, 0)], closed=False), SKl, stroke=4 * k, clip='head', a=0.6)
    u = S['uneven']
    rx = S['eye'] * k
    ry = min(rx * S['eye_tall'], chh * 0.36)
    gap = S['eye_gap'] * k / 2
    ey = (yc + 20 * k + y1 + 8 * k) / 2 + 2 * k
    eye(A, 'l', -gap - 2 * k, ey + 3 * k, rx / math.sqrt(u), ry / math.sqrt(u), GL, lash=C['line'], shade=GLs)
    eye(A, 'r', gap + 2 * k, ey - 3 * k, rx * math.sqrt(u), ry * math.sqrt(u), GL, lash=C['line'], shade=GLs)
    by = yc + 10 * k
    A.part('brow_l', 'head', pivot=(-gap, by))
    A.part('brow_r', 'head', pivot=(gap, by - 3 * k))
    t_ = 6 * k
    A.add('brow_l', pen([(-gap - rx * 0.9, by - t_ + 2 * k, t_), (-gap + rx * 0.7, by - t_, t_), (-gap + rx * 0.7, by + t_, t_), (-gap - rx * 0.9, by + t_ + 2 * k, t_)]), SKd)
    A.add('brow_r', pen([(gap - rx * 0.7, by - 3 * k - t_, t_), (gap + rx * 1.0, by - 1 * k - t_, t_), (gap + rx * 1.0, by - 1 * k + t_, t_), (gap - rx * 0.7, by - 3 * k + t_, t_)]), SKd)
    for sg in (-1, 1):                                             # wipers at rest
        A.add('head', pen([(sg * hc * 0.2, y1 + 6 * k, 0), (sg * hc * 0.62, y1 - 2 * k, 0)], closed=False), TYl, stroke=4 * k, clip='head')

    # ---- wheels in front: tyre, tread, rim, spokes, nuts
    wheels = []
    for i, x in enumerate(wx):
        nm = 'wheel_' + 'lr'[i]
        A.add(nm, oval(x, -r, r, r), TY, name='tyre_' + nm)
        for j in range(8):
            an = math.radians(j * 45)
            A.add(nm, oval(x + r * 0.86 * math.cos(an), -r + r * 0.86 * math.sin(an), r * 0.1, r * 0.05, j * 45 + 90), TYl)
        A.add(nm, oval(x, -r, r * 0.62, r * 0.62), RIM, name='rim_' + nm)
        A.add(nm, oval(x, -r, r * 0.5, r * 0.5), RIMs)
        for j in range(5):
            an = math.radians(j * 72 + 18)
            A.add(nm, pen([(x, -r, 0), (x + r * 0.56 * math.cos(an), -r + r * 0.56 * math.sin(an), 0)], closed=False), RIM, stroke=r * 0.16)
            A.add(nm, oval(x + r * 0.24 * math.cos(an + 0.63), -r + r * 0.24 * math.sin(an + 0.63), r * 0.045, r * 0.045), TYl)
        A.add(nm, oval(x, -r, r * 0.2, r * 0.2), SK)
        A.add(nm, oval(x - r * 0.05, -r - r * 0.05, r * 0.08, r * 0.08), 'paper', a=0.5)
        wheels.append((nm, r))
    face = {'eye_l': 0.2, 'eye_r': 0.2, 'brow_l': 0.22, 'brow_r': 0.22, 'cheeks': 0.1, 'muzzle': 0.1}
    ch = Character(S['name'], A, trail=trail, wheels=wheels, kind='roller', face=face, stiff={'head': 0.0, 'body': 0.5},
                   rest={'yaw': float(S['yaw'])})
    ch.spec = S
    return ch


def check():
    """self-test: every preset of every part builds, draws and keeps the contract"""
    import itertools
    pal = dict(paper=(1, 1, 1), ink=(0.17, 0.16, 0.29), accent=(1, 0.77, 0.19), shadow=(0.2, 0.2, 0.3), pupil=(0.15, 0.14, 0.25),
               mouth=(0.4, 0.13, 0.28), tongue=(1, 0.48, 0.6), fur=(0.79, 0.55, 0.35))
    n = 0
    lists = dict(head=HEADS, body=BODIES, ears=EARS, muzzle=MUZZLES, hair=HAIR, feet=FEET, tail=TAILS, marks=MARKS, nose=NOSES, mask=MASKS, teeth=TEETH, rear=REARS, back=BACKS, arms=(True, False, 'wings'))
    for field, opts in lists.items():
        for o in opts:
            spec = dict(name=f'{field}-{o}', colors=dict(skin='fur', hair='ink', cloth='accent'), legs=30, **{field: o})
            if spec.get('muzzle') == 'none':
                spec.update(nose='human')
            ch = build(spec, pal)
            bad = [f for f in character.audit(ch, min_shapes=50)]
            assert not bad, bad
            n += 1
    for c in CLOTHES:
        ch = build(dict(name=c, colors=dict(skin='fur', cloth='accent'), clothes=(c,), accessories=ACCESSORIES), pal)
        assert not character.audit(ch, min_shapes=60)
        n += 1
    for v in VEHICLES:
        ch = vehicle(dict(name=v, kind=v, colors=dict(skin='fur')), pal)
        bad = character.audit(ch, min_shapes=90)
        assert not bad, bad
        assert 'roll' in character.travel(ch, 40.0)
        n += 1
    print(f'presets: {n} builds pass the audit')


if __name__ == '__main__':
    check()
