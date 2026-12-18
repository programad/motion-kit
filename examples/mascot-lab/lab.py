"""Mascot lab: short clips that try Rive/Spine-style animation in Motion Kit on one mascot (cast.Pom):
the rig made visible, idle, a hop, a big jump, a wave and an IK reach, a head turn through eight feelings, a sung
line, a spoken Portuguese line and three lip-sync methods side by side.

    python examples/mascot-lab/lab.py --sheet out/lab           # a contact strip per clip (PNG) to review
    python examples/mascot-lab/lab.py --page out/lab-page       # index.html + audio: every clip plays live,
                                                                # vector paths drawn in the browser, sound as clock
    python examples/mascot-lab/lab.py --only jump,hop ...       # some clips
Options: --pt-audio <mp3> --pt-words <words.json> --pt-from S --pt-to S   a Portuguese spoken line (not in git)
"""
import argparse
import json
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..')))
from motionkit import rig, lips  # noqa: E402
from motionkit.rig import keys, smooth, lerp, ellipse, States  # noqa: E402
from cast import Mascot, FACES, POSE  # noqa: E402
from lab_util import palette  # noqa: E402

W, H, FPS = 1280, 720, 30
GROUND = 640
PAL = palette()
EX = os.path.abspath(os.path.join(HERE, '..'))
GOAT = dict(audio=os.path.join(EX, 'goat-on-my-car', 'audio', 'goat-on-my-car.mp3'),
            words=os.path.join(EX, 'goat-on-my-car', 'timing', 'words.json'),
            beats=os.path.join(EX, 'goat-on-my-car', 'timing', 'beats.json'), t0=27.7, t1=42.2)
KERF = dict(audio=os.path.join(EX, 'kerfuffle', 'audio', 'narration.mp3'),
            words=os.path.join(EX, 'kerfuffle', 'timing', 'promo', 'words.json'), t0=0.0, t1=9.3)


def floor(cv, t):
    """the floor band the mascot stands in"""
    cv.fill([('M', 0, GROUND - 90), ('L', W, GROUND - 90), ('L', W, H), ('L', 0, H), ('Z',)], 'floor')


def label(cv, s, x=40, y=62, size=30, a=1.0):
    """a clip's caption, top left (a guide: hidden unless guides are on)"""
    cv.guides(lambda: cv.text(s, x, y, size, 'ink', 'l', a))


def gtext(cv, *a, **k):
    """text that is a guide (a caption, a word, a method name): hidden unless guides are on"""
    cv.guides(lambda: cv.text(*a, **k))


def face(name, k=1.0):
    """a feeling's face channels, k of the way from neutral"""
    f = FACES[name]
    return {c: lerp(POSE[c], v, k) for c, v in f.items()}


# ---------------------------------------------------------------- clips: each returns (duration, draw(cv, t), audio)
def clip_cast():
    """the four mascots side by side: each breathes on its own clock, they wave one after another, then hop"""
    names = ['pom', 'pip', 'mochi', 'fig']
    ms = []
    for i, n in enumerate(names):
        def pose(t, i=i):
            br = math.sin(t * math.tau / (2.4 + 0.3 * i) + i)
            wave = keys([(0, 0), (0.8 + i * 1.0, 0), (1.1 + i * 1.0, 1), (1.9 + i * 1.0, 1), (2.2 + i * 1.0, 0)], t)
            hop = max(0.0, math.sin((t - 5.2 - i * 0.12) * math.pi / 0.5)) if 5.2 + i * 0.12 < t < 6.7 + i * 0.12 else 0.0
            joy = 1.0 if hop > 0.05 else 0.0
            return dict(sq=0.03 * br - 0.1 * hop + (0.12 if 0 < hop < 0.25 else 0), y=-70 * hop,
                        lean=0.03 * math.sin(t * 0.9 + i), turn=0.25 * math.sin(t * 0.6 + i * 1.7),
                        look_x=0.5 * math.sin(t * 0.6 + i * 1.7), smile=0.5 + 0.5 * wave, joy=joy,
                        open=0.5 * joy, rx=lerp(14, 60 + 25 * math.sin(t * 10), wave), ry=lerp(100, -90, wave),
                        lx=lerp(-14, -60, hop), ly=lerp(100, -100, hop))
        ms.append(Mascot(n, pose, W * (i + 0.5) / 4, GROUND, 0.92, seed=i))

    def draw(cv, t):
        floor(cv, t)
        for m in ms:
            m.draw(cv, t)
        label(cv, 'Four mascots, one rig: Pom, Pip, Mochi, Fig')
    return 7.5, draw, None


def clip_xray():
    """the rig made visible: bones and outline points over a bending, turning body"""
    def pose(t):
        return dict(lean=0.12 * math.sin(t * 1.6), bend=0.1 * math.sin(t * 1.6 - 0.8), nod=0.08 * math.sin(t * 1.6 - 1.5),
                    sq=0.1 * math.sin(t * 3.2) ** 3, turn=0.5 * math.sin(t * 0.8), smile=0.6,
                    lx=-34 - 60 * max(0, math.sin(t * 1.1)), ly=108 - 150 * max(0, math.sin(t * 1.1)))
    m = Mascot('pom', pose, W * 0.5, GROUND, 1.25)

    def draw(cv, t):
        floor(cv, t)
        m.draw(cv, t, xray=True)
        label(cv, 'The rig: 4 bones bend ONE soft body (no outlines)')
        gtext(cv, 'pink: bones   purple: body points that follow them   ears: springs', 40, 100, 22, 'muted', 'l')
    return 8.0, draw, None


def clip_idle():
    """idle: breathing, sway, glances, blinks"""
    look = [(0, (0, 0)), (1.2, (0, 0)), (1.5, (0.8, -0.2)), (3.0, (0.8, -0.2)), (3.3, (-0.7, 0.1)), (4.6, (-0.7, 0.1)),
            (4.9, (0, 0))]

    def pose(t):
        lx, ly = keys(look, t)
        br = math.sin(t * math.tau / 2.6)
        return dict(sq=0.03 * br, lean=0.04 * math.sin(t * 0.9), nod=0.05 * math.sin(t * 0.9 - 0.6) + lx * 0.06,
                    turn=lx * 0.35, look_x=lx, look_y=ly, smile=0.5, ly=108 - 6 * br, ry=108 - 6 * br)
    m = Mascot('pom', pose, W * 0.5, GROUND, 1.2)

    def draw(cv, t):
        floor(cv, t)
        m.draw(cv, t)
        label(cv, 'Idle: breathing squash, weight sway, glances lead with the eyes')
    return 6.5, draw, None


def hop_pose(t, x0=-420, speed=150, period=0.5, h=70):
    """a hop cycle: x advances, each hop squashes on the ground, stretches up, lands"""
    x = x0 + speed * t
    u = (t % period) / period
    ground = 0.22                                       # share of the cycle on the ground
    if u < ground:
        g = u / ground
        sq = 0.22 * math.sin(math.pi * g)               # squash then push off
        y = 0.0
    else:
        a = (u - ground) / (1 - ground)
        y = -h * 4 * a * (1 - a)
        sq = -0.12 * math.cos(math.pi * a) * (1 - abs(2 * a - 1))
    sw = math.sin(t / period * math.tau)
    return dict(x=x, y=y, sq=sq, lean=0.12, nod=-0.06, bend=0.04 * sw, lx=-70 - 30 * sw, ly=70,
                rx=60 + 30 * sw, ry=70, smile=0.8, look_x=0.5, lfoot=0, rfoot=0)


def clip_hop():
    """a procedural hop across the floor, ears on springs"""
    m = Mascot('mochi', lambda t: hop_pose(t), W * 0.5, GROUND, 0.95)

    def draw(cv, t):
        floor(cv, t)
        m.draw(cv, t)
        label(cv, 'Hop: squash, stretch, the body jiggles, ears and tuft lag')
    return 6.0, draw, None


def clip_jump():
    """one keyframed jump with anticipation, squash and stretch, then a cheer"""
    y = [(0, 0), (0.55, 0), (0.75, -130, 'out'), (1.05, -200, 'out'), (1.35, -130, 'in'), (1.52, 0, 'in'), (6, 0)]
    sq = [(0, 0), (0.25, 0), (0.55, 0.3, 'smooth'), (0.68, -0.28, 'out'), (1.0, -0.02), (1.3, -0.04),
          (1.46, -0.18, 'in'), (1.56, 0.34, 'out'), (1.72, -0.08, 'smooth'), (1.9, 0.04), (2.05, 0)]
    arms = [(0, (-34, 108)), (0.3, (-50, 110)), (0.55, (-80, 60)), (0.7, (-70, -140), 'back'), (1.4, (-70, -140)),
            (1.6, (-120, 20), 'out'), (2.2, (-90, -150), 'back'), (2.8, (-90, -150)), (3.4, (-34, 108))]

    def pose(t):
        ax, ay = keys(arms, t)
        crouch = keys([(0, 0), (0.25, 0), (0.55, 1), (0.68, 0)], t)
        joy = keys([(0, 0), (1.9, 0), (2.1, 1), (3.0, 1), (3.3, 0)], t)
        f = face('surprised', keys([(0, 0), (0.6, 0), (0.75, 1), (1.4, 1), (1.6, 0)], t))
        f.update({k: v for k, v in face('joy', joy).items() if joy > 0.01})
        f.pop('sq', None)
        return dict(y=keys(y, t), sq=keys(sq, t), nod=0.12 * crouch - 0.08 * keys([(0, 0), (0.7, 1), (1.2, 0)], t),
                    lx=ax, ly=ay, rx=-ax, ry=ay, look_y=0.4 * crouch - 0.6 * keys([(0, 0), (0.7, 1), (1.3, 0)], t),
                    **f)
    m = Mascot('fig', pose, W * 0.5, GROUND, 0.85)

    def draw(cv, t):
        floor(cv, t)
        m.draw(cv, t)
        label(cv, 'Jump: anticipation, stretch, hang, squash, overshoot, cheer')
    return 4.0, draw, None


def star(cv, x, y, r, rot=0.0):
    """a five-point star prop"""
    pts = []
    for i in range(10):
        a = rot - math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.48
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    sh = rig.smooth_closed(pts, 0.25)
    cv.fill(sh, 'accent_dark')
    cv.clip(sh)
    cv.fill(sh.with_pts(sh.pts + np.array([-r * 0.12, -r * 0.16])), 'accent')
    cv.unclip()


def clip_reach():
    """a wave, then an IK reach to a drifting star that is caught and held up"""
    cx = W * 0.42

    def star_at(t):
        """the star drifts in, bobs, and is caught at 4.6 s; then it is in the hand"""
        u = smooth((t - 1.8) / 2.0)
        x = lerp(W + 80, cx + 260, u) + 30 * math.sin(t * 2.1)
        y = lerp(200, 270, u) + 22 * math.sin(t * 3.3)
        return np.array([x, y])

    def pose(t):
        wave = keys([(0, 0), (0.3, 1), (2.2, 1), (2.5, 0)], t)
        reach = keys([(0, 0), (3.2, 0), (4.4, 1, 'smooth'), (8, 1)], t)
        sx, sy = star_at(min(t, 4.6))
        lean = 0.22 * keys([(0, 0), (3.2, 0), (4.4, 1), (4.8, 1), (5.4, 0.2)], t)
        f = face('curious', keys([(0, 0), (2.0, 0), (2.4, 1), (4.5, 1), (4.7, 0)], t))
        if t > 4.6:
            f = face('joy', smooth((t - 4.6) / 0.25))
        rx = lerp(34, 70 + 30 * math.sin(t * 9), wave)
        ry = lerp(108, -150, wave)
        lift = keys([(0, 0), (4.8, 0), (5.4, 1)], t)
        d = dict(rx=rx, ry=ry, rbend=lerp(1, -1, wave), reach=reach * (1 - lift), reach_x=sx, reach_y=sy + 8,
                 lean=lean, nod=-0.1 * reach, turn=0.35 * reach + 0.2 * wave,
                 look_x=0.8 * keys([(0, 0), (2.0, 0), (2.4, 1)], t), look_y=-0.5 * reach)
        d.update({k: v for k, v in f.items() if k not in ('look_x', 'look_y')})
        if lift > 0:                                    # the caught star goes up, held high
            d.update(rx=lerp(rx, 60, lift), ry=lerp(ry, -160, lift), rbend=-1)
        return d
    m = Mascot('pip', pose, cx, GROUND, 1.0)

    def draw(cv, t):
        floor(cv, t)
        m.draw(cv, t)
        if t >= 4.6:                                    # caught: it rides on the tip of the arm
            h = m.hand_at(t)
            star(cv, h[0], h[1] - 26, 34, 4.6 * 0.8 + (t - 4.6) * 2)
        if t < 4.6:
            p = star_at(t)
            star(cv, p[0], p[1], 34, t * 0.8)
        label(cv, 'Wave, then reach: the arm aims at a moving star and catches it')
    return 7.0, draw, None


def clip_feel():
    """eight feelings through a state machine with cross-fades"""
    names = ['curious', 'happy', 'surprised', 'sad', 'angry', 'joy', 'sleepy', 'happy']
    turns = [0.6, 0.0, -0.3, -0.5, 0.2, 0.0, 0.3, -0.6]
    body = dict(sad=dict(nod=0.18, sq=0.06, lx=-26, ly=112, rx=26, ry=112),
                angry=dict(lean=0.06, lx=-60, ly=40, rx=60, ry=40),
                surprised=dict(sq=-0.08, lx=-90, ly=-60, rx=90, ry=-60),
                joy=dict(sq=-0.05, lx=-80, ly=-150, rx=80, ry=-150),
                sleepy=dict(nod=0.12, lean=-0.05), happy=dict(lx=-60, ly=80, rx=60, ry=80))
    states = {}
    for i, n in enumerate(names):
        def st(tl, t, n=n, i=i):
            d = dict(FACES[n])
            d.update(body.get(n, {}))
            d['turn'] = turns[i]
            d['sq'] = d.get('sq', 0) + 0.02 * math.sin(t * 2.4)
            return {k: d.get(k, POSE[k]) for k in POSE}
        states[n + str(i)] = st
    plan = [(i * 1.1, n + str(i)) for i, n in enumerate(names)]
    sm = States(states, plan, fade=0.35)

    def pose(t):
        return sm.at(t)[0]
    m = Mascot('mochi', pose, W * 0.5, GROUND, 1.15)

    def draw(cv, t):
        floor(cv, t)
        m.draw(cv, t)
        name = sm.at(max(t - 0.18, 0))[1].rstrip('0123456789')
        label(cv, 'Feelings: a state machine cross-fades face, body and turn')
        gtext(cv, name, W - 60, 120, 44, 'primary_dark', 'r')
    return len(names) * 1.1 + 0.6, draw, None


def clip_look():
    """a firefly drifts round; eyes lead, the head and body follow, ears and tuft swing (Rive pointer-follow)"""
    def fly(t):
        return np.array([W * 0.5 + 420 * math.sin(t * 0.9), 300 + 150 * math.sin(t * 1.7 + 0.6)])
    cx, cy = W * 0.5, GROUND - 170

    def pose(t):
        f = fly(t)
        dx, dy = (f[0] - cx) / 420, (f[1] - cy) / 220
        near = math.exp(-((f[0] - cx) ** 2) / 9000)
        return dict(look_x=max(-1, min(1, dx * 1.2)), look_y=max(-1, min(1, dy)), turn=0.55 * dx,
                    nod=0.12 * dy, lean=0.06 * dx, smile=0.6 + 0.4 * near, cheek=0.6 + 0.4 * near,
                    brow=0.3 * near, sq=-0.05 * near,
                    rx=60 + 80 * max(dx, 0) * near, ry=80 - 180 * near * (dx > 0))
    m = Mascot('pom', pose, cx, GROUND, 1.15)

    def draw(cv, t):
        floor(cv, t)
        m.draw(cv, t)
        f = fly(t)
        glow = rig.ellipse(f[0], f[1], 26, 26)
        cv.gradient(glow, 'radial', (f[0], f[1], 0, f[0], f[1], 26), [(0, 'accent', 0.9), (1, 'accent', 0)])
        cv.fill(rig.ellipse(f[0], f[1], 7, 7), 'accent_dark')
        label(cv, 'Look: eyes lead, head and body follow a moving thing')
    return 8.0, draw, None


def clip_sing():
    """the goat chorus sung with phoneme lip sync and loudness, dancing on its beats"""
    g = GOAT
    words = lips.load_words(g['words'], g['t0'], g['t1'])
    t0 = g['t0']
    segs = lips.from_words([(w, s - t0, e - t0) for w, s, e in words], 'en-us')
    env = lips.envelope(g['audio'], g['t0'], g['t1'])
    env = (env[0] - t0, env[1])
    L = lips.Lips(segs, env)
    bt = json.load(open(g['beats']))
    beats = [b - t0 for b in bt['beats'] if g['t0'] <= b <= g['t1']]
    bars = [b - t0 for b in bt['bars'] if g['t0'] <= b <= g['t1']]

    def since(lst, t):
        prev = [b for b in lst if b <= t]
        return (t - prev[-1], len(prev)) if prev else (9, 0)

    def pose(t):
        db, n = since(beats, t)
        dbar, nb = since(bars, t)
        hit = math.exp(-db * 9)                                     # a bounce on every beat
        side = 1 if nb % 2 else -1
        sway = side * smooth(min(dbar / 0.4, 1))
        m = L.at(t)
        loud = L.loud(t)
        return dict(sq=0.14 * hit - 0.03, y=-14 * math.exp(-((db - 0.18) ** 2) / 0.006),
                    lean=0.1 * sway, nod=-0.06 * sway + 0.05 * hit, turn=0.25 * sway,
                    lx=-60 - 40 * hit, ly=-40 + 60 * (n % 2), rx=60 + 40 * hit, ry=20 - 60 * (n % 2),
                    smile=0.8, brow=0.45 * loud * m['k'], look_x=0.3 * sway, cheek=0.9)
    mm = Mascot('pip', pose, W * 0.5, GROUND, 1.1)

    def draw(cv, t):
        floor(cv, t)
        mm.draw(cv, t, mouth=L.at(t))
        label(cv, 'Sings: phonemes (espeak-ng) + loudness, dances on the tracked beats')
        cur = [w for w, s, e in words if s - t0 - 0.05 <= t <= e - t0 + 0.25]
        if cur:
            gtext(cv, cur[-1], W / 2, 150, 40, 'primary_dark')
    return g['t1'] - g['t0'], draw, (g['audio'], g['t0'], g['t1'])


def clip_compare():
    """one spoken line, three lip-sync methods side by side"""
    k = KERF
    words = lips.load_words(k['words'], k['t0'], k['t1'])
    env = lips.envelope(k['audio'], k['t0'], k['t1'])
    text = ' '.join(w for w, _, _ in words)
    tracks = [('letters (kit today)', lips.Lips(lips.from_words(words, mode='letters'))),
              ('phonemes + loudness', lips.Lips(lips.from_words(words, 'en-us'), env))]
    try:
        tracks.append(('Rhubarb (from the audio)', lips.Lips(lips.from_rhubarb(k['audio'], text, 'en', k['t0'], k['t1']))))
    except Exception as e:                                          # noqa: BLE001
        print('rhubarb skipped:', e)
    ms = []
    for i, (name, L) in enumerate(tracks):
        x = W * (i + 0.5) / len(tracks)
        ms.append((name, L, Mascot('pom', lambda t: dict(smile=0.5, sq=0.02 * math.sin(t * 2.4 + i)), x, GROUND + 40, 0.78,
                                   seed=i)))

    def draw(cv, t):
        floor(cv, t)
        for name, L, m in ms:
            mm = L.at(t)
            m.draw(cv, t, mouth=mm)
            gtext(cv, name, m.X, 150, 26, 'ink')
            gtext(cv, mm['shape'], m.X, 190, 26, 'muted')
        label(cv, 'One spoken line, three lip-sync methods')
        cur = [w for w, s, e in words if s - 0.05 <= t <= e + 0.25]
        if cur:
            gtext(cv, cur[-1], W - 40, 62, 30, 'primary_dark', 'r')
    return k['t1'] - k['t0'], draw, (k['audio'], k['t0'], k['t1'])


def clip_pt(audio, words_path, t0, t1):
    """a Portuguese spoken line with pt-BR phonemes (audio passed in, not in git)"""
    words = lips.load_words(words_path, t0, t1)
    segs = lips.from_words([(w, s - t0, e - t0) for w, s, e in words], 'pt-br')
    env = lips.envelope(audio, t0, t1)
    L = lips.Lips(segs, (env[0] - t0, env[1]))

    def pose(t):
        g = math.sin(t * 1.3)
        loud = L.loud(t)
        return dict(lean=0.05 * g, nod=0.05 * math.sin(t * 2.1) - 0.04 * loud, turn=0.3 * g, look_x=0.3 * g,
                    brow=0.4 * loud, smile=0.35,
                    lx=-80 - 20 * math.sin(t * 2.6), ly=20 + 40 * math.sin(t * 1.7), rx=34, ry=108)
    m = Mascot('pom', pose, W * 0.5, GROUND, 1.1)

    def draw(cv, t):
        floor(cv, t)
        m.draw(cv, t, mouth=L.at(t))
        label(cv, 'Fala (pt-BR): espeak-ng Portuguese phonemes + loudness')
        cur = [w for w, s, e in words if s - t0 - 0.05 <= t <= e - t0 + 0.25]
        if cur:
            gtext(cv, cur[-1], W / 2, 150, 40, 'primary_dark')
    return t1 - t0, draw, (audio, t0, t1)


CLIPS = dict(cast=clip_cast, xray=clip_xray, idle=clip_idle, look=clip_look, hop=clip_hop, jump=clip_jump, reach=clip_reach, feel=clip_feel,
             sing=clip_sing, compare=clip_compare)
NOTES = dict(
    cast='Four original mascots drawn by one class from four short design records: a bear cub, a chick with a '
         'beak, a bunny with long spring ears and a frog. Turn on Guides for labels.',
    look='Rive characters follow the pointer: the eyes move first, then the head turns, '
         'then the body leans; ears and tuft swing behind. The arm waves when the firefly comes close.',
    xray='Turn on Guides to see the rig: four bones (root, hips, belly, head) bend one smooth body, every curve '
         'point follows the bones by weight. The face slides round the body for the turn, the ears are springs.',
    idle='Breathing is a small squash that keeps volume; the weight sways; the eyes lead a glance and the head '
         'follows. Nothing is keyed by hand except the glance times.',
    hop='One procedural hop cycle: squash on contact, push off, stretch up, land. The ears are not animated: '
        'the spring physics reacts to the body\'s acceleration.',
    jump='Keyframes with easing: anticipation crouch, stretch on launch, hang, stretch on the fall, squash on '
         'landing with an overshoot, then a cheer. The ears lag and settle on their own.',
    reach='A wave, then a star floats in and the hand follows it with two-bone IK while the body leans toward '
          'it; caught, the star rides in the mitten.',
    feel='Eight feelings as states of a small state machine; each change cross-fades face, arms, squash and '
         'turn over 0.35 s (Rive blend states).',
    sing='Sound on. English sung line: espeak-ng phonemes spread over each word (the vowel holds on long notes), '
         'loudness scales the jaw, a damped spring smooths the mouth. The body bounces on tracked beats and sways '
         'on bars. This is a full mix (no vocal stem), so loudness is rough.',
    compare='Sound on. The same line three ways: the kit\'s old letter rules, espeak-ng phonemes plus loudness, '
            'and Rhubarb Lip Sync reading the audio. The letter under each name is the current mouth shape '
            '(A closed, B teeth, C open, D wide, E round, F pucker, G f/v, H l, X rest).',
    pt='Som ligado. A Portuguese spoken line: espeak-ng pt-BR phonemes (ç, ão, nh, lh, r) plus loudness. '
       'Audio borrowed for this preview only; it is not in the repo.',
)
TITLES = dict(cast='The cast', xray='The rig', idle='Idle', look='Follow with the eyes', hop='Hop', jump='Jump', reach='Wave and reach', feel='Feelings',
              sing='Sings (English)', compare='Lip sync: 3 methods', pt='Fala (pt-BR)')


def frames(dur, every=None):
    """frame indices of a clip"""
    n = int(dur * FPS)
    return range(n) if every is None else [int(i * FPS) for i in every if i * FPS < n]


def sheet(name, dur, draw, out):
    """eight stills of a clip on one PNG for review"""
    import cairo
    times = list(np.linspace(0.2, dur - 0.2, 8))
    tw, th = W // 2, H // 2
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, tw * 4, th * 2)
    ctx = cairo.Context(surf)
    for i, t in enumerate(times):
        ctx.save()
        ctx.translate((i % 4) * tw, (i // 4) * th)
        ctx.scale(0.5, 0.5)
        ctx.rectangle(0, 0, W, H)
        ctx.clip()
        ctx.set_source_rgba(*PAL['bg'])
        ctx.paint()
        cv = rig.CairoCanvas(ctx, PAL)
        draw(cv, float(t))
        cv.text(f'{t:.2f}s', 20, H - 20, 26, 'muted', 'l')
        ctx.restore()
    surf.write_to_png(out)


def run():
    """the command line: --sheet and/or --page for some or all clips"""
    ap = argparse.ArgumentParser()
    ap.add_argument('--sheet')
    ap.add_argument('--page')
    ap.add_argument('--only')
    ap.add_argument('--pt-audio')
    ap.add_argument('--pt-words')
    ap.add_argument('--pt-from', type=float, default=0.0)
    ap.add_argument('--pt-to', type=float, default=10.0)
    a = ap.parse_args()
    names = a.only.split(',') if a.only else list(CLIPS) + (['pt'] if a.pt_audio else [])
    page = []
    for nm in names:
        if nm == 'pt':
            dur, draw, audio = clip_pt(a.pt_audio, a.pt_words, a.pt_from, a.pt_to)
        else:
            dur, draw, audio = CLIPS[nm]()
        if a.sheet:
            os.makedirs(a.sheet, exist_ok=True)
            sheet(nm, dur, draw, os.path.join(a.sheet, f'{nm}.png'))
            print('sheet', nm)
        if a.page:
            os.makedirs(a.page, exist_ok=True)
            rc = rig.RecordCanvas(PAL)
            for i in frames(dur):
                draw(rc, i / FPS)
                rc.end_frame()
            src = ''
            if audio:
                src = f'{nm}.mp3'
                path, s0, s1 = audio
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(s0), '-to', str(s1), '-i', path,
                                '-af', 'afade=t=in:d=0.15', '-ac', '1', '-b:a', '96k',
                                os.path.join(a.page, src)], check=True)
            data = rc.data(W, H, FPS, 'rgb(255,246,230)')
            fn = f'{nm}.json'
            json.dump(data, open(os.path.join(a.page, fn), 'w'), separators=(',', ':'))
            page.append(dict(name=TITLES.get(nm, nm), sub=f'{dur:.1f} s' + (' · sound' if audio else ''),
                             data=fn, audio=src, note=NOTES.get(nm, '')))
            print('page', nm, len(rc.frames), 'frames', os.path.getsize(os.path.join(a.page, fn)) // 1024, 'KB')
    if a.page:
        open(os.path.join(a.page, 'index.html'), 'w').write(rig.player_page(page, 'Mascot lab: Rive-style rig in Motion Kit'))


if __name__ == '__main__':
    run()
