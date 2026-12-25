"""Mascot lab: short clips that try Rive/Spine-style character animation in Motion Kit on four puppets
(cast.py on motionkit.puppet): every angle from one rig, walk and run cycles, poses, feelings, a pointer-follow
grid, a sung line, a spoken Portuguese line and three lip-sync methods side by side.

    python examples/mascot-lab/lab.py --sheet out/lab           # a contact strip per clip (PNG) to review
    python examples/mascot-lab/lab.py --page out/lab-page       # index.html + audio: every clip plays live,
                                                                # vector paths drawn in the browser, sound as clock
    python examples/mascot-lab/lab.py --mp4 out/lab-mp4         # a small video per clip, for a phone
    python examples/mascot-lab/lab.py --only walk,cycles ...    # some clips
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
from motionkit import rig, lips, puppet  # noqa: E402
from motionkit.rig import smooth, lerp, States  # noqa: E402
from motionkit.puppet import Puppet, POSE, walk, run, idle, wave  # noqa: E402
from cast import CAST, FACES, POSES  # noqa: E402
from lab_util import palette  # noqa: E402
import capi  # noqa: E402
from motionkit import drawn  # noqa: E402
from motionkit import timeline  # noqa: E402
from motionkit import character  # noqa: E402
import crew  # noqa: E402
import zoo  # noqa: E402
import critters  # noqa: E402
import beasts  # noqa: E402
import troupe  # noqa: E402

W, H, FPS = 1280, 720, int(os.environ.get('LAB_FPS', 30))     # LAB_FPS=24 makes a lighter page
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


def full(p):
    """a pose with every channel (POSE defaults under it), so two poses blend channel by channel"""
    return {**POSE, **p}


def blend(a, b, k):
    """pose a to pose b by k (0..1), channel by channel"""
    a, b = full(a), full(b)
    return {c: lerp(a[c], b[c], k) for c in POSE}


def pulse(t, t0, t1, fade=0.3):
    """0..1: on between t0 and t1 with soft edges"""
    return smooth(min(max((t - t0) / fade, 0.0), 1.0)) * (1 - smooth(min(max((t - t1) / fade, 0.0), 1.0)))


# ---------------------------------------------------------------- clips: each returns (duration, draw(cv, t), audio[, extra])
def clip_cast():
    """the four puppets side by side, alive: each turns a little, looks round and waves in turn"""
    ps = []
    for i, n in enumerate(CAST):
        def pose(t, i=i):
            p = idle(t, i * 1.7)
            p.update(turn=28 * math.sin(t * 0.8 + i * 1.3), head_yaw=0.35 * math.sin(t * 1.1 + i * 2.1),
                     look_x=0.6 * math.sin(t * 1.1 + i * 2.1), smile=0.7)
            u = (t - 1.0 - i * 1.6) % 8.0
            if u < 1.7:
                p.update(wave(u, 'r' if i % 2 else 'l'))
            return p
        ps.append(Puppet(CAST[n], pose, W * (i + 0.5) / 4, GROUND, 0.94, seed=i))

    def draw(cv, t):
        floor(cv, t)
        for p in ps:
            p.draw(cv, t)
            gtext(cv, p.name.capitalize(), p.X, 96, 28, 'ink')
        label(cv, 'The cast: four puppets posed in 3D, drawn flat', y=44, size=24)
    return 8.0, draw, None, dict(loop=True)


def clip_turn():
    """a turntable: all four walk in place while they turn through 360 degrees"""
    ps = [Puppet(CAST[n], lambda t, i=i: dict(walk(t, phase=i * 0.2), turn=t * 45.0), W * (i + 0.5) / 4, GROUND, 0.94,
                 seed=i) for i, n in enumerate(CAST)]

    def draw(cv, t):
        floor(cv, t)
        for p in ps:
            p.draw(cv, t)
        label(cv, f'Turntable: one walk cycle seen from every side ({int(t * 45) % 360} degrees)')
    return 8.0, draw, None, dict(loop=True)


def clip_follow():
    """a 13 x 7 grid of stills picked by the pointer: the eyes lead, the head turns and tips, the body follows"""
    nx, ny = 13, 7

    def frame(i):
        u = (i % nx) / (nx - 1) * 2 - 1
        v = (i // nx) / (ny - 1) * 2 - 1
        return dict(turn=26 * u, head_yaw=0.62 * u, head_pitch=0.34 * v, look_x=u, look_y=v, twist=0.2 * u,
                    lean=0.05 * u, head_roll=0.08 * u * v, smile=0.7 - 0.3 * abs(v), brow=-0.5 * v, ear=0.25 * v,
                    tail=0.5 * u, blink=0.0, jiggle=0.0)

    def draw(cv, t):
        floor(cv, t)
        f = frame(int(round(t * FPS)))
        for k, n in enumerate(('miso', 'lia')):              # a new puppet per still: nothing trails between them
            Puppet(CAST[n], lambda t: f, W * (0.3 + 0.4 * k), GROUND, 1.1).draw(cv, 0.0)
        label(cv, 'Follow: move the pointer over the picture')
    return nx * ny / FPS, draw, None, dict(grid=[nx, ny])


def clip_walk():
    """Miso walks in from the left in profile, stops, turns to us, waves, turns and walks on"""
    speed = 2 * 48 * 1.05 / 0.8
    t1 = 4.6
    t3, t4, end = t1 + 2.9, t1 + 3.5, t1 * 2 + 3.7
    going = lambda t: 1 - pulse(t, t1 - 0.25, t4 - 0.1, 0.35)
    xs = np.cumsum([going(i / 120) * speed / 120 for i in range(int(end * 120) + 2)])
    x0 = W / 2 - xs[int(t1 * 120)] - 6

    def pose(t):
        g = going(t)
        p = blend(idle(t), walk(t, 0.8, 48), g)
        k = pulse(t, t1 + 0.1, t3, 0.5)
        p['turn'] = 90 * (1 - k)
        p['x'] = (x0 + xs[int(t * 120)] - W / 2) / 1.05
        u = t - (t1 + 0.7)
        if 0 < u < 1.7:
            p.update(wave(u))
        p['smile'] = 0.6 + 0.4 * k
        p['look_x'] = 0.5 * (1 - k)
        return p
    m = Puppet(CAST['miso'], pose, W / 2, GROUND, 1.05)

    def draw(cv, t):
        floor(cv, t)
        m.draw(cv, t)
        label(cv, 'Walk in, turn, wave, walk on: one rig, the turn is one number')
    return end, draw, None, dict(loop=True)


def clip_cycles():
    """four cycles in place: a walk in profile, a waddle, a run in profile and a run at three-quarter"""
    def waddle(t):
        p = walk(t, 0.62, 22, 9, 3, swing=0.12)
        p.update(lean=0.13 * math.sin(math.tau * t / 0.62 + math.pi / 2), sway=9 * -math.sin(math.tau * t / 0.62 + math.pi / 2),
                 lhx=0.7, lhy=0.7, rhx=0.7, rhy=0.7, turn=62, head_roll=-0.08 * math.sin(math.tau * t / 0.62 + math.pi / 2))
        return p
    spec = [('miso', lambda t: dict(walk(t), turn=90), 'walk'), ('bibo', waddle, 'waddle'),
            ('tuck', lambda t: dict(run(t), turn=90), 'run'), ('lia', lambda t: dict(run(t, 0.46), turn=40, smile=1.0), 'run')]
    ps = [(Puppet(CAST[n], f, W * (i + 0.5) / 4, GROUND, 0.94, seed=i), name) for i, (n, f, name) in enumerate(spec)]

    def draw(cv, t):
        floor(cv, t)
        for p, name in ps:
            p.draw(cv, t)
            gtext(cv, name, p.X, 110, 28, 'ink')
        label(cv, 'Cycles: walk, waddle, run (feet planted by IK, arms against legs)', y=44, size=24)
    return 7.2, draw, None, dict(loop=True)


def _states(table, hold, turn, extra=None):
    names = list(table)
    states = {}
    for i, n in enumerate(names):
        def st(tl, t, n=n, i=i):
            p = full(dict(idle(t), **table[n]))
            p['turn'] = turn(i) if callable(turn) else turn
            if extra:
                p.update(extra(n, tl))
            return p
        states[n] = st
    return names, States(states, [(i * hold, n) for i, n in enumerate(names)], fade=0.38)


def clip_poses():
    """Lia goes through body poses as states that cross-fade"""
    names, sm = _states(POSES, 1.25, lambda i: 30 if i % 2 == 0 else -30)
    m = Puppet(CAST['lia'], lambda t: sm.at(t)[0], W / 2, GROUND, 1.25)

    def draw(cv, t):
        floor(cv, t)
        m.draw(cv, t)
        label(cv, 'Poses: states that cross-fade (hands are placed by IK)')
        gtext(cv, sm.at(max(t - 0.18, 0))[1], W - 60, 120, 44, 'primary_dark', 'r')
    return len(names) * 1.25 + 0.5, draw, None, dict(loop=True)


def clip_feel():
    """Tuck goes through eight feelings as states, turning his head between them"""
    names, sm = _states(FACES, 1.15, 20, lambda n, tl: dict(head_yaw=0.3 * math.sin(tl * 2.0)))
    m = Puppet(CAST['tuck'], lambda t: sm.at(t)[0], W / 2, GROUND + 10, 1.3)

    def draw(cv, t):
        floor(cv, t)
        m.draw(cv, t)
        label(cv, 'Feelings: face, head, ears and body change together')
        gtext(cv, sm.at(max(t - 0.18, 0))[1], W - 60, 120, 44, 'primary_dark', 'r')
    return len(names) * 1.15 + 0.5, draw, None, dict(loop=True)


def clip_rig():
    """Miso walking and turning with the joints drawn (a guide: turn Guides on)"""
    m = Puppet(CAST['miso'], lambda t: dict(walk(t), turn=90 - 90 * pulse(t, 2.0, 5.0, 1.2)), W / 2, GROUND, 1.2)

    def draw(cv, t):
        floor(cv, t)
        m.draw(cv, t, xray=True)
        label(cv, 'The rig: joints in space, limbs by IK, tail and ears trail on springs')
    return 7.2, draw, None, dict(loop=True)


def clip_sing():
    """the goat chorus sung by Bibo with phoneme lip sync and loudness, dancing on its beats"""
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
        sway = side * (2 * smooth(min(dbar / 0.4, 1)) - 1)       # from the other side, never a jump
        loud = L.loud(t)
        odd = n % 2
        return dict(bob=12 * hit, sq=0.05 * hit, turn=30 * sway, lean=0.07 * sway, head_roll=-0.1 * sway,
                    head_yaw=-0.25 * sway, twist=0.15 * sway,
                    lhx=0.85, lhy=0.25 - 0.55 * hit * odd, lhz=0.2, rhx=0.85, rhy=0.25 - 0.55 * hit * (1 - odd), rhz=0.2,
                    lfy=12 * hit * odd, rfy=12 * hit * (1 - odd), smile=0.8, brow=0.45 * loud, look_x=0.3 * sway,
                    cheek=0.9, tail=0.5 * sway)
    mm = Puppet(CAST['bibo'], pose, W * 0.5, GROUND, 1.3)

    def draw(cv, t):
        floor(cv, t)
        mm.draw(cv, t, mouth=L.at(t))
        label(cv, 'Sings: phonemes (espeak-ng) + loudness, dances on the tracked beats')
        cur = [w for w, s, e in words if s - t0 - 0.05 <= t <= e - t0 + 0.25]
        if cur:
            gtext(cv, cur[-1], W / 2, 130, 40, 'primary_dark')
    return g['t1'] - g['t0'], draw, (g['audio'], g['t0'], g['t1'])


def clip_compare():
    """one spoken line, three lip-sync methods side by side"""
    k = KERF
    words = lips.load_words(k['words'], k['t0'], k['t1'])
    env = lips.envelope(k['audio'], k['t0'], k['t1'])
    text = ' '.join(w for w, _, _ in words)
    tracks = [('letters (kit before)', lips.Lips(lips.from_words(words, mode='letters'))),
              ('phonemes + loudness', lips.Lips(lips.from_words(words, 'en-us'), env))]
    try:
        tracks.append(('Rhubarb (from the audio)', lips.Lips(lips.from_rhubarb(k['audio'], text, 'en', k['t0'], k['t1']))))
    except Exception as e:                                          # noqa: BLE001
        print('rhubarb skipped:', e)
    ms = []
    for i, (name, L) in enumerate(tracks):
        x = W * (i + 0.5) / len(tracks)
        ms.append((name, L, Puppet(CAST['lia'], lambda t, i=i: dict(idle(t, i), smile=0.5, turn=-14 + 14 * i), x,
                                   GROUND + 50, 1.3, seed=i)))

    def draw(cv, t):
        floor(cv, t)
        for name, L, m in ms:
            mm = L.at(t)
            m.draw(cv, t, mouth=mm)
            gtext(cv, name, m.X, 120, 26, 'ink')
            gtext(cv, mm['shape'], m.X, 156, 26, 'muted')
        label(cv, 'One spoken line, three lip-sync methods', y=50)
        cur = [w for w, s, e in words if s - 0.05 <= t <= e + 0.25]
        if cur:
            gtext(cv, cur[-1], W - 40, 50, 30, 'primary_dark', 'r')
    return k['t1'] - k['t0'], draw, (k['audio'], k['t0'], k['t1'])


def clip_pt(audio, words_path, t0, t1):
    """a Portuguese spoken line with pt-BR phonemes (audio passed in, not in git), Miso talking with his hands"""
    words = lips.load_words(words_path, t0, t1)
    segs = lips.from_words([(w, s - t0, e - t0) for w, s, e in words], 'pt-br')
    env = lips.envelope(audio, t0, t1)
    L = lips.Lips(segs, (env[0] - t0, env[1]))

    def pose(t):
        g = math.sin(t * 1.3)
        loud = L.loud(t)
        p = idle(t)
        p.update(turn=24 * g, head_yaw=0.2 * math.sin(t * 2.1), head_pitch=-0.06 * loud, look_x=0.3 * g,
                 brow=0.4 * loud, smile=0.35, twist=0.1 * g,
                 lhx=0.55 + 0.15 * math.sin(t * 2.6), lhy=0.35 - 0.25 * loud, lhz=0.5,
                 rhx=0.5 - 0.1 * math.sin(t * 2.2), rhy=0.45 - 0.2 * loud * math.sin(t * 3.1) ** 2, rhz=0.5)
        return p
    m = Puppet(CAST['miso'], pose, W * 0.5, GROUND, 1.25)

    def draw(cv, t):
        floor(cv, t)
        m.draw(cv, t, mouth=L.at(t))
        label(cv, 'Fala (pt-BR): espeak-ng Portuguese phonemes + loudness')
        cur = [w for w, s, e in words if s - t0 - 0.05 <= t <= e - t0 + 0.25]
        if cur:
            gtext(cv, cur[-1], W / 2, 110, 40, 'primary_dark')
    return t1 - t0, draw, (audio, t0, t1)


def clip_capi():
    """Capi, the drawn mascot, alive at rest: breath, blinks, glances, a soft strum, parts that trail"""
    def pose(t):
        gx = 9 * math.sin(t * 0.8) * smooth(min(abs(math.sin(t * 0.4)) * 3, 1))
        sw = math.sin(t * math.pi / 2)
        return drawn.blend(capi.REST, {'body': dict(rot=1 * sw, bend=4 * sw), 'head': dict(rot=-5 * sw + 2 * math.sin(t * 1.3)),
                                       'pupil_l': dict(dx=gx, dy=-2), 'pupil_r': dict(dx=gx * 1.1, dy=-2),
                                       'strum': math.sin(t * math.pi * 2), 'keys': {'happy': 0.25 + 0.25 * sw, 'wide': 0.4},
                                       'foot_r': dict(dy=-7 * max(0.0, math.sin(t * math.pi * 2)))}, 1.0)
    c = capi.Capi(pose)

    def draw(cv, t):
        floor(cv, t)
        c.draw(cv, t, W * 0.5, GROUND, 0.98)
        label(cv, 'Capi: one fur outline, a body that bends, hand-placed shapes on top')
    return 8.0, draw, None


def clip_capi_act():
    """Capi goes through big poses: each is reached with a dip, an overshoot, and ears, fruit and scarf trailing"""
    P = capi.POSES
    plan = [(0.0, P['rest']), (0.8, P['wave']), (2.8, P['lean']), (4.4, P['happy']), (6.0, P['sing']), (7.8, P['oops']),
            (9.6, P['rest'])]
    names = ['rest', 'wave', 'lean', 'happy', 'sing', 'oops', 'rest']

    def pose(t):
        p = drawn.act(plan, t, 0.8)
        wv = pulse(t, 1.5, 2.7, 0.25)
        if wv:
            p = dict(p)
            p['hand_r'] = dict(p.get('hand_r', {}), rot=p.get('hand_r', {}).get('rot', 0.0) + 24 * wv * math.sin(t * 13))
            h = dict(p.get('hands', {}))
            if 'arm_r' in h:
                h['arm_r'] = (h['arm_r'][0] + 12 * wv * math.sin(t * 13), h['arm_r'][1])
                p['hands'] = h
        return p
    c = capi.Capi(pose)

    def draw(cv, t):
        floor(cv, t)
        c.draw(cv, t, W * 0.5, GROUND, 0.98)
        cur = [n for (t0, _), n in zip(plan, names) if t >= t0][-1]
        label(cv, 'Poses: ' + cur)
    return 11.0, draw, None


def clip_capi_wear():
    """Capi dressed: glasses that sit on the face and a vest cut by the body's outline, bending with it"""
    P = capi.POSES
    plan = [(0.0, P['rest']), (1.0, P['happy']), (2.6, P['lean']), (4.4, P['wave']), (6.2, P['rest'])]
    c = capi.Capi(lambda t: drawn.act(plan, t, 0.8))

    def draw(cv, t):
        floor(cv, t)
        capi.ART.draw(cv, dict(c.pose(t), wear={'glasses', 'vest'}), W * 0.5, GROUND, 0.98)
        label(cv, 'Dressed: glasses on the face, a vest cut by the body outline')
    return 7.5, draw, None


def clip_capi_sing():
    """Capi sings the goat chorus: drawn mouth shapes blended from phonemes and loudness, dancing on the beats"""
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
        hit = smooth(min(db / 0.09, 1)) * math.exp(-max(db - 0.09, 0) * 8)      # lands on the beat, never jumps
        side = 1 if nb % 2 else -1
        sway = side * (2 * smooth(min(dbar / 0.45, 1)) - 1)
        m = L.at(t)
        loud = L.loud(t)
        odd = n % 2
        return drawn.blend(capi.REST, {
            'body': dict(rot=4 * sway, bend=16 * sway, dy=10 * hit, sy=-0.05 * hit + 1.0, sx=0.035 * hit + 1.0),
            'head': dict(rot=-21 * sway, dy=6 * hit), 'uke': dict(rot=-5 * sway),
            'foot_l': dict(dy=-18 * hit * odd * max(sway, 0), rot=16 * hit * odd * max(sway, 0)),
            'foot_r': dict(dy=-18 * hit * (1 - odd) * max(-sway, 0), rot=-16 * hit * (1 - odd) * max(-sway, 0)),
            'brow_l': dict(dy=-12 * loud, rot=-8 * loud), 'brow_r': dict(dy=-14 * loud, rot=8 * loud),
            'pupil_l': dict(dx=7 * sway), 'pupil_r': dict(dx=8 * sway), 'strum': (1 if odd else -1) * (2 * smooth(min(db / 0.14, 1)) - 1) if n else -1.0,
            'keys': {'open': min(m['open'] * 1.35, 1.1), 'wide': min(max((m['width'] - 0.95) * 5, 0), 1) * (1 - m['round']), 'round': m['round'],
                     'tongue': m['tongue'], 'happy': 0.35 + 0.4 * loud, 'blink': 0.0}}, 1.0)
    c = capi.Capi(pose)

    def draw(cv, t):
        floor(cv, t)
        c.draw(cv, t, W * 0.5, GROUND, 0.98)
        label(cv, 'Sings: drawn mouth shapes blended from phonemes and loudness')
        cur = [w for w, s, e in words if s - t0 - 0.05 <= t <= e - t0 + 0.25]
        if cur:
            gtext(cv, cur[-1], W / 2, 110, 40, 'primary_dark')
    return g['t1'] - g['t0'], draw, (g['audio'], g['t0'], g['t1'])


def clip_capi_parts():
    """Capi taken apart and put back: every part is its own drawing"""
    A = capi.ART
    rest = capi.Capi(lambda t: capi.REST, blinks=False)
    far = {'head': (0, -70), 'ear_l': (-60, -30), 'ear_r': (60, -30), 'tuft': (-20, -50), 'fruit': (50, -60), 'leaf': (30, -24),
           'eye_l': (-150, 10), 'eye_r': (170, 0), 'brow_l': (-110, -40), 'brow_r': (120, -46), 'scarf': (-330, 60),
           'scarf_tail': (-40, 60), 'uke': (330, 40), 'foot_l': (-150, 30), 'foot_r': (150, 30)}

    def draw(cv, t):
        floor(cv, t)
        e = smooth(min(max((t - 0.8) / 1.2, 0), 1)) - smooth(min(max((t - 5.0) / 1.2, 0), 1))
        p = rest.pose(t)
        for n, (dx, dy) in far.items():
            d = dict(p.get(n, {}))
            d['dx'] = d.get('dx', 0.0) + dx * e
            d['dy'] = d.get('dy', 0.0) + dy * e
            p[n] = d
        h = dict(p['hands'])
        h['arm_l'] = (h['arm_l'][0] - 150 * e, h['arm_l'][1] - 10 * e)
        h['arm_r'] = (h['arm_r'][0] + 130 * e, h['arm_r'][1] + 30 * e)
        p['hands'] = h
        A.draw(cv, p, W * 0.5, GROUND - 20 * e, 0.98 - 0.22 * e)
        label(cv, 'The drawing taken apart')
    return 7.0, draw, None


def clip_crew_act():
    """six mascots built from specs go through the same poses: one acting, scaled to each body"""
    names = ['rafa', 'pio', 'maya', 'leo', 'beto']
    order = ['rest', 'happy', 'wave', 'lean', 'sing', 'oops', 'rest']
    times = [0.0, 0.7, 1.9, 3.3, 4.6, 5.9, 7.2]
    actors = []
    for i, n in enumerate(names):
        ch = crew.CREW[n]
        P = character.standard_poses(ch)
        plan = [(t0, P[o]) for t0, o in zip(times, order)]

        def pose(t, plan=plan, i=i):
            p = drawn.act(plan, t - 0.07 * i, 0.75)
            wv = pulse(t - 0.07 * i, 2.5, 3.3, 0.2)
            if wv and 'arm_r' in p.get('hands', {}):
                p = dict(p)
                h = dict(p['hands'])
                h['arm_r'] = (h['arm_r'][0] + 10 * wv * math.sin(t * 13), h['arm_r'][1])
                p['hands'] = h
                p['hand_r'] = dict(p.get('hand_r', {}), rot=p.get('hand_r', {}).get('rot', 0.0) + 22 * wv * math.sin(t * 13))
            return p
        actors.append(ch.actor(pose))

    def draw(cv, t):
        floor(cv, t)
        for i, a in enumerate(actors):
            a.draw(cv, t, 150 + 245 * i, GROUND, 0.5)
        cur = [o for t0, o in zip(times, order) if t >= t0][-1]
        label(cv, 'Five more mascots from specs, one acting: ' + cur)
    return 8.2, draw, None


def clip_crew_talk():
    """a girl, a dog and a car share a narration: whoever speaks is lip-synced, the others turn their heads to listen"""
    g = KERF
    words = lips.load_words(g['words'], g['t0'], g['t1'])
    t0 = g['t0']
    segs = lips.from_words([(w, s - t0, e - t0) for w, s, e in words], 'en-us')
    env = lips.envelope(g['audio'], g['t0'], g['t1'])
    L = lips.Lips(segs, (env[0] - t0, env[1]))
    names = ['lia', 'dudu', 'bibi']
    xs = [210, 585, 1020]
    n = len(words)
    cuts = [words[n // 3][1] - t0, words[2 * n // 3][1] - t0]

    def turn_of(t):
        """who speaks at t, as a soft number 0..2"""
        return smooth(min(max((t - cuts[0] + 0.2) / 0.4, 0), 1)) + smooth(min(max((t - cuts[1] + 0.2) / 0.4, 0), 1))
    actors = []
    for i, nm in enumerate(names):
        ch = crew.CREW[nm]

        def pose(t, ch=ch, i=i):
            who = turn_of(t)
            mine = max(1.0 - abs(who - i), 0.0)                    # 1 while this one speaks
            m, loud = L.at(t), L.loud(t)
            keys = {k: v * mine for k, v in character.say(m, smile=0.5).items()}
            keys['wide'] = max(keys['wide'], 0.5 * (1 - mine))
            keys['happy'] = 0.3 + 0.3 * (1 - mine)
            look = min(max(who - i, -1.0), 1.0)                    # the others look at the speaker
            return drawn.blend(ch.rest, {
                'yaw': ch.rest.get('yaw', 0.0) + (22.0 if ch.kind != 'roller' else 12.0) * look,
                'turn': 0.85 * look, 'nod': 0.25 * mine * math.sin(t * 5.0),
                'body': dict(rot=2 * look + 2 * mine * math.sin(t * 2.4), bend=7 * look, dy=4 * mine * loud),
                'head': dict(rot=5 * look + 6 * mine * math.sin(t * 3.1)),
                'brow_l': dict(dy=-12 * mine * loud), 'brow_r': dict(dy=-14 * mine * loud),
                'pupil_l': dict(dx=7 * look), 'pupil_r': dict(dx=8 * look), 'keys': keys}, 1.0)
        actors.append(ch.actor(pose))

    def draw(cv, t):
        floor(cv, t)
        for a, x, sc in zip(actors, xs, (0.74, 0.74, 0.8)):
            a.draw(cv, t, x, GROUND, sc)
        label(cv, 'Any mascot talks: one lip sync, heads turn to the speaker')
        cur = [w for w, s, e in words if s - t0 - 0.05 <= t <= e - t0 + 0.25]
        if cur:
            gtext(cv, cur[-1], W / 2, 110, 40, 'primary_dark')
    return g['t1'] - g['t0'], draw, (g['audio'], g['t0'], g['t1'])


def clip_crew_go():
    """a truck and a bus roll and a cat walks: `travel` moves a walker on its feet and a roller on its wheels"""
    tuco, juba, mimi = crew.CREW['tuco'], crew.CREW['bus'], crew.CREW['mimi']
    dur = 7.0

    def dist(t, t_in, speed, t_stop):
        """pixels covered: eases off from t_in, eases to a stop at t_stop"""
        u = min(max((t - t_in) / (t_stop - t_in), 0.0), 1.0)
        return speed * (t_stop - t_in) * (u * u * (3 - 2 * u))
    ride = {}

    def mover(ch, x0, t_in, speed, t_stop, extra=None):
        def pose(t):
            d = dist(t, t_in, speed, t_stop)
            v = (dist(t + 0.05, t_in, speed, t_stop) - dist(t - 0.05, t_in, speed, t_stop)) / 0.1
            p = drawn.blend(ch.rest, character.travel(ch, d), 1.0)
            b = dict(p.get('body', {}))
            if ch.kind == 'roller':
                b['bend'] = b.get('bend', 0.0) - 0.05 * (dist(t + 0.15, t_in, speed, t_stop) - 2 * d + dist(t - 0.15, t_in, speed, t_stop)) / 0.0225 * 0.2
            p['body'] = b
            p['keys'] = dict(p.get('keys', {}), happy=0.5, wide=0.7, open=0.25 * min(abs(v) / 200.0, 1.0))
            if ch.kind == 'roller':                                 # side on while it drives, turning to the lens as it stops
                p['yaw'] = ch.rest['yaw'] + (90.0 - ch.rest['yaw']) * smooth(min(abs(v) / 160.0, 1.0))
            else:                                                  # a walker faces where it goes
                p['yaw'] = 62.0 * math.copysign(smooth(min(abs(v) / 70.0, 1.0)), v)
            return p
        ride[ch.name] = (ch.actor(pose), x0, t_in, speed, t_stop)
    mover(tuco, -400, 0.2, 235, 4.6)
    mover(juba, -1620, 0.6, 300, 6.2)
    mover(mimi, 1420, 0.3, -105, 4.4)

    def draw(cv, t):
        floor(cv, t)
        for nm, sc, y in (('Juba', 0.62, GROUND - 40), ('Mimi', 0.6, GROUND - 8), ('Tuco', 0.72, GROUND + 20)):
            a, x0, t_in, speed, t_stop = ride[nm]
            a.draw(cv, t, x0 + dist(t, t_in, speed, t_stop), y, sc)
        label(cv, 'Vehicles keep the same contract: wheels turn, bodies rock, faces act')
    return dur, draw, None


def clip_crew_turn():
    """five mascots turn all the way round on the spot: front, three-quarter, side and back from one drawing each"""
    names = ['mimi', 'dudu', 'lia', 'kai', 'bibi']
    xs = [130, 365, 600, 830, 1100]
    actors = []
    for i, n in enumerate(names):
        ch = crew.CREW[n]

        def pose(t, ch=ch, i=i):
            u = min(max((t - 0.5 - 0.1 * i) / 4.8, 0.0), 1.0)
            sw = math.sin(t * 2.2 + i)
            return drawn.blend(ch.rest, {'yaw': ch.rest.get('yaw', 0.0) + 360.0 * (u * u * (3 - 2 * u)), 'body': dict(bend=3 * sw),
                                         'head': dict(rot=3 * sw), 'keys': {'happy': 0.5, 'wide': 0.7}}, 1.0)
        actors.append(ch.actor(pose))

    def draw(cv, t):
        floor(cv, t)
        for a, x in zip(actors, xs):
            a.draw(cv, t, x, GROUND, 0.52 if a.ch.kind != 'roller' else 0.46)
        label(cv, 'Every side from one drawing: front, three-quarter, side, back')
    return 6.0, draw, None


def clip_crew_faces():
    """three mascots go through the twelve named expressions together"""
    names = ['nino', 'nana', 'pipa']
    ex = list(character.EXPRESSIONS)
    step = 0.62
    actors = []
    for i, n in enumerate(names):
        ch = crew.CREW[n]
        E = [character.express(ch, e) for e in ex]
        plan = [(j * step, drawn.blend(ch.rest, E[j], 1.0)) for j in range(len(ex))] + [(len(ex) * step, ch.rest)]

        def pose(t, plan=plan, i=i):
            p = drawn.act(plan, t - 0.05 * i, 0.5)
            p['yaw'] = 16.0 * math.sin(t * 0.9 + i * 1.3)
            return p
        actors.append(ch.actor(pose, blinks=False))

    def draw(cv, t):
        floor(cv, t)
        for i, a in enumerate(actors):
            a.draw(cv, t, 230 + 410 * i, GROUND, 0.86)
        label(cv, 'Expressions: ' + ex[min(int(max(t, 0) / step), len(ex) - 1)])
    return len(ex) * step + 0.8, draw, None


def clip_zoo_turn():
    """six zoo animals turn all the way round on the spot, one after the other"""
    names = ['tito', 'gigi', 'tigo', 'croco', 'pingo', 'juju']
    actors = []
    for i, n in enumerate(names):
        ch = zoo.CAST[n]

        def pose(t, ch=ch, i=i):
            u = min(max((t - 0.4 - 0.12 * i) / 4.8, 0.0), 1.0)
            sw = math.sin(t * 2.2 + i)
            return drawn.blend(ch.rest, {'yaw': ch.rest.get('yaw', 0.0) + 360.0 * (u * u * (3 - 2 * u)), 'body': dict(bend=3 * sw),
                                         'head': dict(rot=3 * sw), 'keys': {'happy': 0.5, 'wide': 0.7}}, 1.0)
        actors.append(ch.actor(pose))

    def draw(cv, t):
        floor(cv, t)
        for i, a in enumerate(actors):
            a.draw(cv, t, 120 + 208 * i, GROUND, 0.46)
        label(cv, 'The zoo turns round: trunk, long neck, stripes, snout, beak, tail')
    return 6.0, draw, None


def clip_zoo_act():
    """five zoo animals act the standard poses and change expression while they turn a little both ways"""
    names = ['popo', 'bambu', 'soneca', 'olga', 'mel']
    order = ['happy', 'wave', 'sing', 'oops', 'lean']
    faces = ['laugh', 'cheeky', 'surprised', 'shy', 'wink']
    actors = []
    for i, n in enumerate(names):
        ch = zoo.CAST[n]
        P = character.standard_poses(ch)
        plan = [(0.0, ch.rest)]
        for j in range(5):
            k = (i + j) % 5
            plan.append((0.4 + j * 1.0, drawn.blend(P[order[k]], character.express(ch, faces[k]), 0.6)))
        plan.append((5.5, ch.rest))

        def pose(t, plan=plan, i=i):
            p = drawn.act(plan, t, 0.55)
            p['yaw'] = 24.0 * math.sin(t * 0.8 + i * 1.1)
            return p
        actors.append(ch.actor(pose))

    def draw(cv, t):
        floor(cv, t)
        for i, a in enumerate(actors):
            a.draw(cv, t, 150 + 245 * i, GROUND, 0.56)
        label(cv, 'The same poses and faces on any animal, turned a little both ways')
    return 6.2, draw, None


def clip_snouts():
    """four animals with a muzzle, a trunk or a beak turn slowly, close up, while their mouths move"""
    cast = [(crew.CAST, 'rafa'), (zoo.CAST, 'croco'), (zoo.CAST, 'tito'), (zoo.CAST, 'lolo')]
    actors = []
    for i, (C, n) in enumerate(cast):
        ch = C[n]

        def pose(t, ch=ch, i=i):
            u = min(max((t - 0.4) / 7.2, 0.0), 1.0)
            op = 0.5 + 0.5 * math.sin(t * 5.0 + i)
            return drawn.blend(ch.rest, {'yaw': ch.rest.get('yaw', 0.0) + 360.0 * u, 'keys': {'open': 0.7 * op, 'wide': 0.5, 'happy': 0.4}}, 1.0)
        actors.append(ch.actor(pose))

    def draw(cv, t):
        floor(cv, t)
        for i, a in enumerate(actors):
            a.draw(cv, t, 175 + 310 * i, GROUND, 0.74)
        label(cv, 'Each snout has its own profile: a fox tapers, a crocodile is long, a parrot hooks')
    return 8.0, draw, None


def _turners(cast, span, lab_, x0, dx, scale, dur, wave=False):
    """a row of mascots that turn all the way round, slowly, one beside the other"""
    actors = []
    for i, (C, n) in enumerate(cast):
        ch = C[n]
        P = character.standard_poses(ch) if wave else None

        def pose(t, ch=ch, i=i, P=P):
            u = min(max((t - 0.4 - 0.1 * i) / span, 0.0), 1.0)
            sw = math.sin(t * 2.2 + i)
            p = drawn.blend(ch.rest, {'yaw': ch.rest.get('yaw', 0.0) + 360.0 * u, 'body': dict(bend=2 * sw), 'keys': {'happy': 0.5, 'wide': 0.6}}, 1.0)
            if P and u >= 1.0:
                p = drawn.blend(p, P['wave'], min((t - 0.4 - 0.1 * i - span) / 0.4, 1.0))
            return p
        actors.append(ch.actor(pose))

    def draw(cv, t):
        floor(cv, t)
        for i, a in enumerate(actors):
            a.draw(cv, t, x0 + dx * i, GROUND, scale)
        label(cv, lab_)
    return dur, draw, None


def clip_bodies():
    """five body plans turn all the way round: a snail, a bee, a tiger on four legs, an owl with wings, a snake"""
    return _turners([(zoo.CAST, n) for n in ('caco', 'zizi', 'tigo4', 'olga', 'sisi')], 6.4,
                    'Body plans: a crawler, a flyer, four legs, a bird, a snake. One face kit on all', 150, 250, 0.5, 7.8)


def clip_bodies2():
    """five more: a slug, a dragonfly, an elephant on four legs, a parrot, a caterpillar"""
    return _turners([(zoo.CAST, n) for n in ('lele', 'lilo', 'tito4', 'lolo', 'lala')], 6.4,
                    'More body plans: a slug, a dragonfly, an elephant, a parrot, a caterpillar', 150, 250, 0.5, 7.8)


def clip_critters_alive():
    """the three just standing: breath, weight, looks and blinks, each part a few frames after the part it hangs on"""
    dur = 10.0
    actors = [(critters.Critter(nm, t1=dur, seed=sd), x, sc) for nm, x, sc, sd in (('owl', 250, 0.74, 3), ('bee', 660, 0.8, 8), ('snail', 1040, 0.8, 5))]

    def draw(cv, t):
        floor(cv, t)
        for c, x, sc in actors:
            c.draw(cv, t, x, GROUND, sc)
        label(cv, 'Just standing: breath, weight, looks, blinks')
    return dur, draw, None


CUES = dict(owl=[(1.0, 'wave'), (3.2, 'hop'), (5.0, 'glad'), (6.6, 9.4, 'talk'), (10.0, 'startled'), (11.8, 15.4, 'dance')],
            bee=[(1.6, 'glad'), (3.6, 'buzz'), (5.6, 8.2, 'talk'), (8.8, 'wave'), (10.4, 13.6, 'dance'), (14.2, 'startled')],
            snail=[(2.0, 'curious'), (4.2, 'glad'), (6.0, 9.0, 'asleep'), (9.6, 'look_up'), (11.2, 14.2, 'dance'), (14.8, 'shy')])


def clip_critters_cues():
    """the three told what to do by name on one clock, as a Rive character's triggers and states are fired: each action is
    acted and comes home, each state is on between two times, and their life (breath, looks, blinks) never stops under it"""
    dur = 17.0
    actors = []
    for nm, x, sc in (('owl', 250, 0.74), ('bee', 660, 0.8), ('snail', 1040, 0.8)):
        c = critters.Critter(nm, t1=dur, blink_at=[q[0] for q in CUES[nm]])
        for q in CUES[nm]:
            c.do(q[-1], q[0], until=q[1] if len(q) == 3 else None)
        actors.append((c, x, sc, CUES[nm]))

    def draw(cv, t):
        floor(cv, t)
        for c, x, sc, cues in actors:
            c.draw(cv, t, x, GROUND, sc)
            for q in cues:                                           # the name of what it was told, while it does it
                end = q[1] if len(q) == 3 else q[0] + 1.4
                a = pulse(t, q[0], end, 0.25)
                if a > 0.01:
                    cv.text(q[-1], x, GROUND + 52, 26, 'ink', 'c', a)
        label(cv, 'Told what to do, by name, on one clock')
    return dur, draw, None


def clip_critters():
    """an owl, a bee and a snail drawn one by one, each acting its poses with its own anatomy"""
    spots = (('owl', 250, 0.74, 0.0), ('bee', 660, 0.8, 0.6), ('snail', 1040, 0.8, 1.2))
    actors = []
    dur = 17.0
    for nm, x, sc, off in spots:
        art, rest, poses, follow, alive = critters.CAST[nm]
        order = [k for k in poses if k != 'rest']
        plan = [(0.0, rest)] + [(1.2 + off + j * 1.9, poses[k]) for j, k in enumerate(order)] + [(1.2 + off + len(order) * 1.9, rest)]
        actors.append((critters.Critter(nm, lambda t, plan=plan, nm=nm: critters.acted(nm, plan, t), looks=False, t1=dur,
                                        blink_at=[p[0] for p in plan[2::2]]), x, sc))

    def draw(cv, t):
        floor(cv, t)
        for c, x, sc in actors:
            c.draw(cv, t, x, GROUND, sc)
        label(cv, 'Each one is its own drawing: no shared face')
    return dur, draw, None


def clip_critters_sing():
    """the three sing and dance the goat chorus: each dances in its own body, on the beat, and turns its head with the bars"""
    g = GOAT
    words = lips.load_words(g['words'], g['t0'], g['t1'])
    t0 = g['t0']
    dur = g['t1'] - g['t0']
    segs = lips.from_words([(w, s - t0, e - t0) for w, s, e in words], 'en-us')
    env = lips.envelope(g['audio'], g['t0'], g['t1'])
    L = lips.Lips(segs, (env[0] - t0, env[1]))
    bt = json.load(open(g['beats']))
    beats = [b - t0 for b in bt['beats'] if g['t0'] <= b <= g['t1']]
    bars = [b - t0 for b in bt['bars'] if g['t0'] <= b <= g['t1']]
    ck = timeline.beat_clock(beats, 30)
    actors = []
    for i, (nm, x, sc) in enumerate((('owl', 250, 0.74), ('bee', 660, 0.8), ('snail', 1040, 0.8))):
        rest = critters.CAST[nm][1]

        def pose(t, rest=dict(rest, yaw=dict(owl=0.0, bee=44.0, snail=54.0)[nm])):      # they sing to us
            keys = critters.talk(L.at(t))
            keys['glad'] = 0.3 + 0.5 * L.loud(t)
            return timeline.merge(rest, {'keys': keys})
        turns = [b - 0.1 for b in bars]
        c = critters.Critter(nm, pose, looks=False, t1=dur, blink_at=turns[1::2])
        off = ck(bars[0]) + (1.0 if i == 1 else 0.0)                 # the bar's first beat is the clip's first; the bee sways the other way
        c.show.play('base', critters.dance_clip(nm), at=0.25, fade=0.45, clock=lambda t, off=off: ck(t) - off)
        c.show.play('weight', None, at=0.25, fade=0.45)
        lk = timeline.Clip(int(dur * 60) + 1, loop=False)             # the head turns with the bars, the eyes a little ahead of it
        v = 0.0
        for ch in ('look.eyes', 'look.head', 'look.body'):
            lk.key(ch, 0, 0.0)
        for j, tb in enumerate(turns):
            nv = 0.55 if (j + i) % 2 else -0.55
            f = max(int(tb * 60), 1)
            for ch in ('look.eyes', 'look.head', 'look.body'):
                lk.key(ch, f, v, 'hold').key(ch, f + 40, nv)
            v = nv
        lk.stagger({'look.head': 5, 'look.body': 11})
        c.show.play('look', lk)
        actors.append((c, x, sc))

    def draw(cv, t):
        floor(cv, t)
        for c, x, sc in actors:
            c.draw(cv, t, x, GROUND, sc)
        label(cv, 'They sing and dance, each in its own body')
    return dur, draw, (g['audio'], g['t0'], g['t1'])


def clip_critters_go():
    """the three cross the stage, each in its own way: the owl hops, the bee flies a wavy line, the snail crawls"""
    dur = 9.0
    lanes = (('owl', 150, 420, 0.6, 2.0, 0, 5), ('bee', 130, 1010, 0.6, 0.3, -270, 5), ('snail', 800, 300, 0.62, 0.0, 0, 6))   # the bee passes overhead
    actors = []
    for nm, x0, span, sc, t0, up, cyc in lanes:
        rest = critters.CAST[nm][1]
        ta, tb = 0.4 + t0, dur - 1.0

        def where(t, nm=nm, span=span, ta=ta, tb=tb, cyc=cyc):
            return critters.travel(nm, min(max((t - ta) / (tb - ta), 0.0), 1.0), span, cyc)

        def pose(t, nm=nm, rest=rest, where=where, up=up, sc=sc, ta=ta, tb=tb):
            x, add = where(t)
            p = timeline.merge(rest, add if ta <= t <= tb else {})
            if up:                                                   # higher in the air: the body rises, the shadow stays on the ground
                p = timeline.merge(p, {'body': dict(dy=up / sc)})
            going = timeline.ease('ease', (t - ta + 0.55) / 0.5) * (1 - timeline.ease('ease', (t - tb - 0.1) / 0.6))
            home, way, lead = dict(owl=(0.0, 62.0, 10.0), bee=(36.0, 84.0, 14.0), snail=(44.0, 86.0, 8.0))[nm]
            return critters.face(nm, p, home + (way - home) * going, lead * going)      # it turns to where it is going, then back to us
        c = critters.Critter(nm, pose, looks=False, t1=dur, blink_at=(ta - 0.5, tb + 0.15))
        for layer, clip in critters.LIFE[nm]().items():              # it stands and breathes before it sets off and after it arrives
            c.show.play(layer, None, at=ta - 0.15, fade=0.25).play(layer, clip, at=tb, fade=0.4)
        actors.append((c, where, x0, sc, up))

    def draw(cv, t):
        floor(cv, t)
        for c, where, x0, sc, up in actors:
            c.draw(cv, t, x0 + where(t)[0], GROUND, sc)
        label(cv, 'Each one travels in its own way')
    return dur, draw, None


def clip_critters_turn():
    """every direction: each one turns all the way round on the spot in eight stops, its head first, its body after it, and
    what hangs from it last"""
    dur = 12.0
    steps = [0.6 + k * 1.3 for k in range(8)]

    def step(t, t0, d=0.8, curve='ease'):
        return timeline.ease(curve, (t - t0) / d)
    actors = []
    for i, (nm, x, sc) in enumerate((('owl', 250, 0.74), ('bee', 660, 0.8), ('snail', 1040, 0.72))):
        rest = critters.CAST[nm][1]
        d, slow = 0.09 * i, (1.0, 1.0, 1.35)[i]                      # one after the other, and a snail takes its time

        def pose(t, nm=nm, rest=rest, d=d, slow=slow):
            yaw = sum(45.0 * step(t, t0 + d + 0.12, 0.95 * (1.0 + 0.2 * (slow > 1.0)), critters.ARRIVE) for t0 in steps)
            lead = sum(20.0 * (step(t, t0 + d, 0.5 * slow) - step(t, t0 + d + 0.35, 0.7 * slow)) for t0 in steps)
            return critters.face(nm, rest, yaw, lead)
        c = critters.Critter(nm, pose, looks=False, t1=dur, blink_at=[t0 + d for t0 in steps])
        actors.append((c, x, sc))

    def draw(cv, t):
        floor(cv, t)
        for c, x, sc in actors:
            c.draw(cv, t, x, GROUND, sc)
        label(cv, 'Every direction')
    return dur, draw, None


def clip_beasts():
    """animals grown whole, from two legs to twenty: they walk all the way round, and nobody told a leg when to be in front"""
    dur, cast = 12.0, (('flamingo', 150, 356, 0.62), ('fox', 430, 352, 0.72), ('dragon', 765, 352, 0.7), ('spider', 1096, 352, 0.78),
                       ('ladybird', 220, 664, 0.86), ('octopus', 610, 664, 0.8), ('centipede', 1010, 658, 0.94))

    def draw(cv, t):
        for y in (300, 610):                                           # two shelves to stand on
            cv.fill([('M', 0, y), ('L', W, y), ('L', W, y + 86), ('L', 0, y + 86), ('Z',)], 'floor')
        for i, (nm, x, y, sc) in enumerate(cast):
            wide = dict(flamingo=70, fox=130, dragon=150, spider=170, ladybird=130, octopus=180, centipede=170)[nm]
            cv.fill(rig.ellipse(x, y - 3, wide * sc, 14 * sc), 'ink', 0.10)
            yaw = 360.0 * t / dur - 28.0 * i
            pace = dict(flamingo=1.0, fox=1.25, dragon=1.0, spider=1.5, ladybird=1.75, octopus=0.5, centipede=1.25)[nm]
            near = (t + 0.7 * i) % 3.4
            blink = max(1.0 - abs(near - 0.12) / 0.1, 0.0)
            beasts.BEASTS[nm].draw(cv, dict(yaw=yaw, walk=pace * t, go=1.0, t=t, blink=blink), x, y, sc)
        label(cv, 'Any number of legs')
    return dur, draw, None


def clip_critters_talk():
    """the three share a narration: a beak, a bee's small jaws and a snail's mouth each take the shapes of the sounds,
    the speaker nods on the loud syllables, and the other two turn to listen"""
    g = KERF
    words = lips.load_words(g['words'], g['t0'], g['t1'])
    t0 = g['t0']
    dur = g['t1'] - g['t0']
    segs = lips.from_words([(w, s - t0, e - t0) for w, s, e in words], 'en-us')
    env = lips.envelope(g['audio'], g['t0'], g['t1'])
    L = lips.Lips(segs, (env[0] - t0, env[1]))
    n = len(words)
    cuts = [words[n // 3][1] - t0, words[2 * n // 3][1] - t0]

    def who(t):
        return timeline.ease('ease', (t - cuts[0] + 0.2) / 0.4) + timeline.ease('ease', (t - cuts[1] + 0.2) / 0.4)
    # where each one looks while the owl, then the bee, then the snail speaks (the speaker looks at us)
    looks = dict(owl=(0.0, 0.5, 0.6), bee=(-0.8, 0.0, 0.9), snail=(-1.0, -0.8, 0.0))
    actors = []
    for i, (nm, x, sc) in enumerate((('owl', 250, 0.74), ('bee', 660, 0.8), ('snail', 1040, 0.8))):
        rest = dict(critters.CAST[nm][1], yaw=dict(owl=0.0, bee=50.0, snail=62.0)[nm])

        def pose(t, i=i, rest=rest):
            mine = max(1.0 - abs(who(t) - i), 0.0)
            loud = L.loud(t) * mine
            keys = {k: v * mine for k, v in critters.talk(L.at(t)).items()}
            keys['glad'] = 0.5 * (1 - mine)
            return timeline.merge(rest, {'keys': keys, 'head': dict(dy=5.0 * loud - 1.5 * mine, rot=-4.0 * loud), 'body': dict(bend=-3.0 * loud, sy=1.0 + 0.012 * loud)})
        c = critters.Critter(nm, pose, looks=False, t1=dur, blink_at=[cuts[0] - 0.25, cuts[1] - 0.25])
        lk = timeline.Clip(int(dur * 60) + 1, loop=False)
        v = looks[nm][0]
        for ch in ('look.eyes', 'look.head', 'look.body'):
            lk.key(ch, 0, 0.0).key(ch, 30, v)
        for cut, nv in zip(cuts, looks[nm][1:]):
            f = int((cut - 0.25) * 60)
            for ch in ('look.eyes', 'look.head', 'look.body'):
                lk.key(ch, f, v, 'hold').key(ch, f + 27, nv)
            v = nv
        lk.stagger({'look.head': 5, 'look.body': 11})
        c.show.play('look', lk)
        actors.append((c, x, sc))

    def draw(cv, t):
        floor(cv, t)
        for c, x, sc in actors:
            c.draw(cv, t, x, GROUND, sc)
        label(cv, 'One voice, three mouths: a beak, small jaws, a snail')
    return dur, draw, (g['audio'], g['t0'], g['t1'])


def clip_bodies_act():
    """four body plans act the standard poses and faces from a three-quarter view"""
    names = ['olga', 'tigo4', 'zizi', 'caco']
    order = ['happy', 'wave', 'sing', 'oops', 'lean']
    faces = ['laugh', 'cheeky', 'surprised', 'shy', 'wink']
    actors = []
    for i, n in enumerate(names):
        ch = zoo.CAST[n]
        P = character.standard_poses(ch)
        plan = [(0.0, ch.rest)]
        for j in range(5):
            k = (i + j) % 5
            plan.append((0.4 + j * 1.0, drawn.blend(P[order[k]], character.express(ch, faces[k]), 0.6)))
        plan.append((5.5, ch.rest))

        def pose(t, plan=plan, i=i, ch=ch):
            p = drawn.act(plan, t, 0.55)
            p['yaw'] = ch.rest.get('yaw', 0.0) + 22.0 * math.sin(t * 0.8 + i * 1.1)
            return p
        actors.append(ch.actor(pose))

    def draw(cv, t):
        floor(cv, t)
        for i, a in enumerate(actors):
            a.draw(cv, t, 190 + 300 * i, GROUND, 0.6)
        label(cv, 'The same poses and faces on a bird, four legs, a flyer and a crawler')
    return 6.2, draw, None


def clip_garden():
    """five small animals of the garden turn all the way round: a house, wings, feelers, a coil, no arms"""
    return _turners([(zoo.CAST, n) for n in ('caco', 'joca', 'bela', 'zizi', 'sisi')], 6.0,
                    'The garden: a snail, a ladybird, a butterfly, a bee, a snake', 150, 245, 0.54, 7.4)


def clip_garden2():
    """five more small animals turn all the way round: a caterpillar, an ant, a worm, a grasshopper, a dragonfly"""
    return _turners([(zoo.CAST, n) for n in ('lala', 'fifi', 'mimo', 'gafa', 'lilo')], 6.0,
                    'More of the garden: a caterpillar, an ant, a worm, a grasshopper, a dragonfly', 150, 245, 0.6, 7.4)


def clip_arms():
    """four mascots turn slowly, close up: the far arm goes behind the body, tusks and snouts stay on"""
    return _turners([(zoo.CAST, 'bambu'), (crew.CAST, 'theo'), (zoo.CAST, 'tito'), (zoo.CAST, 'lobo')], 7.2,
                    'The far arm goes behind the body; tusks and a snout stay on through the turn', 175, 310, 0.72, 8.4, wave=True)


# the troupe on one row: where each stands, how big it is drawn, which way it faces at rest
ROW = (('otto', 115, 0.56, 14), ('nina', 282, 0.6, 8), ('bramble', 455, 0.52, 4), ('gloop', 625, 0.6, 0), ('wisp', 785, 0.58, -4),
       ('tux', 945, 0.64, -8), ('mimi', 1135, 0.56, -38))
TROUPE_CUES = dict(otto=[(1.0, 'wave'), (3.0, 6.0, 'talk'), (6.6, 'shrug'), (9.0, 'laugh'), (11.2, 15.0, 'dance'), (15.6, 'surprised')],
                   nina=[(1.4, 'hop'), (3.4, 'cheer'), (5.4, 'sad'), (7.6, 'surprised'), (9.6, 'wave'), (11.4, 15.0, 'dance'), (15.8, 'laugh')],
                   bramble=[(1.8, 'surprised'), (3.8, 'laugh'), (6.0, 'cross'), (8.2, 11.0, 'talk'), (11.6, 15.0, 'dance'), (15.6, 'cheer')],
                   gloop=[(1.2, 'cheer'), (3.2, 'hop'), (5.2, 'shrug'), (7.4, 10.6, 'asleep'), (11.0, 15.0, 'dance'), (15.4, 'wave')],
                   wisp=[(1.6, 'wave'), (3.6, 'surprised'), (5.8, 'laugh'), (8.0, 'sad'), (10.4, 15.0, 'dance'), (15.8, 'hop')],
                   tux=[(1.2, 'hop'), (3.4, 6.4, 'talk'), (7.0, 'wave'), (9.0, 'cheer'), (11.0, 15.0, 'dance'), (15.4, 'shrug')],
                   mimi=[(2.0, 'wave'), (4.0, 'hop'), (6.0, 9.0, 'asleep'), (9.6, 'surprised'), (11.6, 15.0, 'dance'), (15.6, 'laugh')])


def clip_troupe():
    """seven new characters told what to do by name on one clock: two little monsters, a ghost, a child, a tall man, a cat and a
    penguin, with the same acting on very different bodies, and their own life (breath, looks, blinks) under it"""
    dur = 18.0
    actors = []
    for nm, x, sc, yaw in ROW:
        c = troupe.Member(nm, yaw=yaw, t1=dur, blink_at=[q[0] for q in TROUPE_CUES[nm]])
        for q in TROUPE_CUES[nm]:
            c.do(q[-1], q[0], until=q[1] if len(q) == 3 else None)
        actors.append((c, x, sc, TROUPE_CUES[nm]))

    def draw(cv, t):
        floor(cv, t)
        for c, x, sc, cues in actors:
            cv.fill(rig.ellipse(x, GROUND - 2, 60 * sc / 0.66, 9), 'ink', 0.08)
            c.draw(cv, t, x, GROUND, sc)
            for q in cues:
                end = q[1] if len(q) == 3 else q[0] + 1.4
                a = pulse(t, q[0], end, 0.25)
                if a > 0.01:
                    cv.text(q[-1], x, GROUND + 48, 22, 'ink', 'c', a)
        label(cv, 'A troupe, told what to do by name')
    return dur, draw, None


def clip_troupe_turn():
    """the seven turn all the way round while they walk on the spot, then face us and wave"""
    dur = 11.0
    actors = []
    for i, (nm, x, sc, yaw) in enumerate(ROW):
        c = troupe.Member(nm, t1=dur, seed=11 + i)
        c.do('walk', 0.3, until=8.6).do('wave', 9.0 + 0.12 * i)
        actors.append((c, x, sc, i))

    def draw(cv, t):
        floor(cv, t)
        for c, x, sc, i in actors:
            u = min(max((t - 0.6 - 0.15 * i) / 7.6, 0.0), 1.0)
            yaw = 360.0 * (u * u * (3 - 2 * u))
            cv.fill(rig.ellipse(x, GROUND - 2, 60 * sc / 0.66, 9), 'ink', 0.08)
            c.draw(cv, t, x, GROUND, sc, yaw=yaw)
        label(cv, 'All the way round, walking')
    return dur, draw, None


CLIPS = dict(troupe=clip_troupe, troupe_turn=clip_troupe_turn, critters_cues=clip_critters_cues, critters_alive=clip_critters_alive, critters=clip_critters, critters_sing=clip_critters_sing, critters_go=clip_critters_go, critters_turn=clip_critters_turn, critters_talk=clip_critters_talk, beasts=clip_beasts, bodies=clip_bodies, bodies2=clip_bodies2, bodies_act=clip_bodies_act, garden=clip_garden, garden2=clip_garden2, arms=clip_arms, snouts=clip_snouts, zoo_turn=clip_zoo_turn, zoo_act=clip_zoo_act, crew_turn=clip_crew_turn, crew_faces=clip_crew_faces, crew_act=clip_crew_act, crew_talk=clip_crew_talk, crew_go=clip_crew_go, capi=clip_capi, capi_act=clip_capi_act, capi_sing=clip_capi_sing, capi_wear=clip_capi_wear, capi_parts=clip_capi_parts, cast=clip_cast, turn=clip_turn, follow=clip_follow, walk=clip_walk, cycles=clip_cycles, poses=clip_poses,
             feel=clip_feel, sing=clip_sing, compare=clip_compare, rig=clip_rig)
NOTES = dict(
    troupe='Seven new characters: a one-eyed monster, a tall shaggy monster, a ghost, a child, a tall man, a cat on four legs and a '
           'penguin. Each is grown from forms in space and dressed by hand (faces, hair, horns, clothes, fur, a beak), with soft '
           'shading. They all answer to the same names (wave, hop, cheer, surprised, shrug, sad, cross, laugh; talk, dance, walk, '
           'asleep), each on its own body: the cat waves a front paw, the penguin a flipper, the ghost has no legs to hop on.',
    troupe_turn='They walk on the spot and turn all the way round. Nobody says which arm, leg, ear or horn is in front: at every '
                'point what is nearest is what is painted.',
    critters_cues='Each critter has a short list of what it can be told to do, the way a Rive character has triggers and states: '
                  'actions (wave, hop, glad, startled...) are acted and come back to rest; states (talk, dance, asleep) are on '
                  'between two times. Their breath, looks and blinks keep going underneath. New soft shading: blurred shades and '
                  'a body lit from above.',
    critters_alive='Built the way Rive\'s character files are: poses a few frames apart on 16 to 27 channels, one ease, and every '
                   'part taking the beat a few frames after the part it hangs on. On top, as separate layers: a shift of weight, '
                   'looks with the eyes ahead of the head, and blinks that shut fast, hold, and pop open.',
    critters='Each pose is acted, not faded: the face changes first, the body backs away a little before it goes, arrives a '
             'touch past the pose and settles, and the loose parts arrive last.',
    critters_sing='Each dance is a keyed clip locked to the beats: down and squashed on the beat, up between beats, the sway '
                  'over a bar, the beat running out through wings, tufts, legs and stalks. The mouths take open, round and wide shapes.',
    beasts='Two legs, four, six, eight, twenty, two wings, eight arms. Each animal is only its forms in space; nobody says which leg is in '
           'front. At every point of the picture what is nearest is what is painted (motionkit.anatomy), so they can face any way.',
    critters_go='They turn to where they are going, travel, and turn back to us. A hop with a crouch, a push, open wings and a landing '
                'that gives; a flight that banks with trailing legs; a crawl where the neck reaches, the foot stretches and the '
                'house is pulled up last.',
    critters_turn='All the way round, a stop at each eighth. The bee and the snail are built in space: a long animal has a front, a '
                  'back and everything between, and what is far goes behind what is near. The owl shows the back of its head, '
                  'and its far wing goes behind its body.',
    critters_talk='The speaker nods on the loud syllables; the other two turn to listen, eyes first.',
    bodies='A body plan is a preset like any other part: a long body behind a raised chest (slug, snail, snake, caterpillar), an '
           'abdomen behind a thorax in the air (bee, dragonfly), a barrel and hind legs behind the chest (four legs), wings for arms and '
           'talons (birds). The long body foreshortens as the animal turns.',
    bodies2='The face kit (eyes, brows, mouth, snout, expressions, lip sync) is the same on every body.',
    bodies_act='The standard poses move wings where another mascot has arms; an animal with no arms acts with its head and body.',
    garden='Ten small animals join the zoo (36 animals now). Wings, a snail\'s house, feelers, a snake\'s coil, wing cases and a body '
           'with no arms or feet are preset parts, so any spec can ask for them.',
    garden2='Every one of them passes the same standard test as the big animals.',
    arms='An arm on the far side slides in behind the edge of the body with its hand, its sleeve and its shade. The front and the '
         'back show two arms, a side shows one.',
    snouts='A muzzle, a trunk, a beak and a cap brim are small round forms on the head. What is drawn on them wraps round them, so a '
           'mouth is seen from the side in profile and is gone when the head has turned away.',
    zoo_turn='Six of the 26 zoo animals (examples/mascot-lab/zoo.py). Each is a short spec built by motionkit.presets; a trunk, a muzzle '
             'or a beak goes behind the head when the animal turns away.',
    zoo_act='Every mascot passes one standard test (python -m motionkit.mascot_test): every side, pose, expression, talk, travel, '
            'and nothing that pops.',
    crew_turn='Each mascot is ONE front drawing. What is drawn on the head and the body wraps round them as they turn (eyes slide to the '
              'edge and go out of sight, the snout stands out in profile, hair and clothes cover the back). A vehicle is a box: a side, '
              'a nose with the eyes in the windscreen and the mouth in the grille, and a tail.',
    crew_faces='Twelve named expressions (character.express) made of the same eye, brow and mouth keys on every mascot.',
    crew_act='Six mascots built by motionkit.presets from short specs (head, ears, muzzle, hair, body, clothes, accessories, '
             'colours). They keep one contract (motionkit.character), so one set of poses, scaled to each body, moves them all.',
    crew_talk='The same lip sync drives any mouth, and a head turns without a second drawing: eyes, brows and muzzle '
              'slide across the head and squash toward its edge. The car keeps the same contract with a stiffer neck.',
    crew_go='A vehicle is a character too: wheels turn by the distance covered, the body rocks on its springs, the '
            'face acts. A walker covers ground on its feet with the same call.',
    cast='Four original puppets from four design records: a fox, a penguin, a dinosaur and a child. Each is balls '
         'and soft tubes placed in space and drawn flat, so the arms belong to the body (same colour, starting '
         'inside the shoulder) and every part hides behind the right thing.',
    turn='Scrub the bar to stop at any angle. Nothing is redrawn per view: the snout, tail, spikes, hair and hat '
         'are forms in space, and the face is laid on the head, so it turns and hides behind its edge.',
    follow='No play button here: move the pointer (or a finger) over the picture. 91 stills in a 13 x 7 grid, picked '
           'by where the pointer is, the way a Rive pointer input drives a blend.',
    walk='The walk cycle plants each foot with IK and carries the body over it; the travel speed is tied to the '
         'stride so the feet do not slide. The turn to the viewer is the same rig turned by one number.',
    cycles='Each cycle is a pose function of time that works at any angle and on any design: the same walk code '
           'moves a fox and (with a wider sway) a penguin; the same run moves a dinosaur and a child.',
    poses='Each pose is a short dict (where the hands go, how the body bends). The state machine cross-fades them.',
    feel='Eight feelings as states. The face is on the head\'s surface, so it stays right while the head turns.',
    rig='Turn on Guides to see the joints. Elbows and knees come from IK with a hint for which way they bend; the '
        'tail, ears and scarf follow their places with weight, simulated from the first frame so any frame is exact.',
    sing='Sound on. English sung line: espeak-ng phonemes spread over each word, loudness scales the jaw; the beak\'s '
         'lower half drops. The body bounces on tracked beats and sways on bars. This is a full mix (no vocal '
         'stem), so loudness is rough.',
    compare='Sound on. The same line three ways: the kit\'s old letter rules, espeak-ng phonemes plus loudness, '
            'and Rhubarb Lip Sync reading the audio. With Guides on, the letter under each name is the mouth shape.',
    pt='Som ligado. A Portuguese spoken line: espeak-ng pt-BR phonemes plus loudness. '
       'Audio borrowed for this preview only; it is not in the repo.',
)
TITLES = dict(troupe='NEW: a troupe of seven', troupe_turn='NEW: the troupe turns round', critters_cues='NEW: told what to do', critters_alive='Just standing', critters='They act', critters_sing='They sing and dance', critters_go='They travel', critters_turn='NEW: all the way round', critters_talk='They talk', beasts='NEW: any number of legs', bodies='Body plans', bodies2='More body plans', bodies_act='Bodies act', garden='The garden', garden2='More of the garden', arms='Arms, tusks, snouts', snouts='Snouts turn', zoo_turn='The zoo turns', zoo_act='The zoo acts', crew_turn='Every side', crew_faces='Expressions', crew_act='More mascots, one acting', crew_talk='Any mascot talks', crew_go='Vehicles and a walker', capi='NEW: Capi, a drawn mascot', capi_act='NEW: Capi, big poses', capi_sing='NEW: Capi sings', capi_parts='NEW: Capi taken apart', capi_wear='NEW: Capi dressed', cast='The cast (generated)', turn='Turntable (every angle)', follow='Follow the pointer', walk='Walk, turn, wave',
              cycles='Walk and run cycles', poses='Poses', feel='Feelings', rig='The rig', sing='Sings (English)',
              compare='Lip sync: 3 methods', pt='Fala (pt-BR)')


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


def _popped(nm, first, last, step, sc=0.25, data=None):
    """the pop check over frames first..last of a clip: (what popped, the worst blob, the quickest move). data = a recording that
    starts at `first`: its frames are played, not drawn again"""
    import cairo
    res = CLIPS[nm]()
    draw, bad = res[1], []

    def shot(t):
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, int(W * sc), int(H * sc))
        ctx = cairo.Context(surf)
        ctx.scale(sc, sc)
        ctx.set_source_rgba(*PAL['bg'])
        ctx.paint()
        cv = rig.CairoCanvas(ctx, PAL)
        cv.show_guides = False
        i = round(t * FPS, 6) - first
        if data and i == int(i) and 0 <= i < len(data['frames']):
            rig.play(data, int(i), cv)
        else:
            draw(cv, t)
        return np.frombuffer(surf.get_data(), np.uint8).reshape(int(H * sc), -1, 4)[:, :, :3].astype(np.int16)

    def blob(a, b):
        ch = np.abs(a - b).max(axis=2) > 40
        er = ch.copy()                                       # keep only what changed as a BLOB: a moving edge is a
        for dy in range(-POP_R, POP_R + 1):                  # thin strip and erodes away, a flipped layer does not
            for dx in range(-POP_R, POP_R + 1):
                er &= np.roll(np.roll(ch, dy, 0), dx, 1)
        return int(er.sum())
    prev, worst, fast = None, 0, 0
    for i in range(first, last, step):
        a = shot(i / FPS)
        if prev is not None:
            n = blob(a, prev)
            if n > POP_AREA:                                 # a jump, or only something quick? Draw the half frame:
                mid = shot((i - step / 2) / FPS)             # motion splits into two smaller changes, a pop does not
                half = max(blob(mid, prev), blob(a, mid))
                if half > 0.7 * n or n > FAST_AREA:
                    bad.append(f'{nm}: pop at {i / FPS:.2f} s (a blob of {n} quarter-pixels changes in one frame'
                               + (', too fast to read)' if half <= 0.7 * n else ')'))
                else:
                    fast = max(fast, n)
                    n = 0
            worst = max(worst, n)
        prev = a
    return bad, worst, fast


def pops(names, step=1, jobs=None):
    """the pop check: draw every frame of each clip small and compare neighbours. A frame that changes much more
    than the frames round it is a pop (a layer that flips, a part that appears): listed with its time. The frames are
    shared out over the computer's cores."""
    from concurrent.futures import ProcessPoolExecutor
    bad, jobs = [], jobs or os.cpu_count() or 1
    with ProcessPoolExecutor(jobs) as pool:
        for nm in names:
            res = CLIPS[nm]()
            if len(res) > 3 and 'grid' in res[3]:
                continue
            n = int(res[0] * FPS)
            cuts = [n * k // jobs // step * step for k in range(jobs)] + [n]
            parts = [pool.submit(_popped, nm, a, min(b + step, n), step) for a, b in zip(cuts, cuts[1:])]      # each part ends on the next one's first frame
            bad += _pops_of(nm, [p.result() for p in parts])
    print('\n'.join(bad) if bad else 'pops: none')
    return bad


def _pops_of(nm, parts):
    """say what the pop check found in the parts of a clip"""
    print(f'pops {nm}: worst blob {max(p[1] for p in parts)} (limit {POP_AREA}), quickest move {max(p[2] for p in parts)} (limit {FAST_AREA})', flush=True)
    return [x for p in parts for x in p[0]]


POP_R = 3                  # at quarter size: a strip up to 6 px wide (24 px of the film) is motion, not a pop
FAST_AREA = 260            # a move that changes more than this in one frame is too violent to read
POP_AREA = 12              # more solid changed pixels than this in one frame is a pop


def _record(nm, a, b, last=0):
    """frames a..b of a clip as a recording, and (last = the clip's number of frames) what the pop check finds in it"""
    draw = CLIPS[nm]()[1]
    rc = rig.RecordCanvas(PAL)
    for i in range(a, b):
        draw(rc, i / FPS)
        rc.end_frame()
    data = rc.data(W, H, FPS, 'rgb(255,246,230)')
    found = _popped(nm, a, min(b + 1, last), 1, data=data) if last else None
    data.pop('_built', None)
    return data, found


def _page(nm, out, data):
    """write a clip's recording for the live page into a folder (its data and its sound); returns what player_page needs"""
    dur, _, audio, extra = (*CLIPS[nm](), {})[:4]
    src = ''
    if audio:
        src = f'{nm}.mp3'
        path, s0, s1 = audio
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(s0), '-to', str(s1), '-i', path,
                        '-af', 'afade=t=in:d=0.15', '-ac', '1', '-b:a', '96k', os.path.join(out, src)], check=True)
    fn = os.path.join(out, f'{nm}.json')
    size = 0
    for k, text in enumerate(rig.pack_parts(data), 1):         # the artifact host takes files up to 32 MiB
        with open(fn if k == 1 else os.path.join(out, f'{nm}.{k}.json'), 'w') as f:
            f.write(text)
        size += len(text)
    print('page', nm, len(data['frames']), 'frames', size // 1024, 'KB', flush=True)
    return dict(extra, name=TITLES.get(nm, nm), sub='pointer' if 'grid' in extra else f'{dur:.1f} s' + (' · sound' if audio else ''),
                data=f'{nm}.json', audio=src, note=NOTES.get(nm, ''))


def _mp4(nm, out, data):
    """a clip's recording as a small video with its sound, for a phone (a preview, never a master)"""
    import cairo
    from motionkit.render import TO_709, AS_709
    audio = CLIPS[nm]()[2]
    snd = ['-ss', str(audio[1]), '-to', str(audio[2]), '-i', audio[0], '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '128k',
           '-shortest'] if audio else []
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', *snd,
                            '-vf', TO_709, '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', *AS_709, '-movflags', '+faststart',
                            os.path.join(out, f'{nm}.mp4')], stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(surf)
    cv = rig.CairoCanvas(ctx, PAL)
    for i in range(len(data['frames'])):
        ctx.set_source_rgba(*PAL['bg'])
        ctx.paint()
        rig.play(data, i, cv)
        surf.flush()
        enc.stdin.write(surf.get_data())
    enc.stdin.close()
    if enc.wait():
        raise RuntimeError(f'{nm}: ffmpeg failed')
    print('mp4', nm, flush=True)


def main():
    """the command line: --sheet, --page and/or --mp4 for some or all clips"""
    ap = argparse.ArgumentParser()
    ap.add_argument('--sheet')
    ap.add_argument('--page')
    ap.add_argument('--mp4', help='a folder for small videos of the clips')
    ap.add_argument('--only')
    ap.add_argument('--pops', action='store_true', help='check every clip for frames that pop (with --page or --mp4: in what is recorded)')
    ap.add_argument('--pt-audio')
    ap.add_argument('--pt-words')
    ap.add_argument('--pt-from', type=float, default=0.0)
    ap.add_argument('--pt-to', type=float, default=10.0)
    a = ap.parse_args()
    names = a.only.split(',') if a.only else list(CLIPS) + (['pt'] if a.pt_audio else [])
    if a.pops and not (a.page or a.mp4):
        sys.exit(1 if pops([n for n in names if n != 'pt']) else 0)
    if a.pt_audio:
        CLIPS['pt'] = lambda: clip_pt(a.pt_audio, a.pt_words, a.pt_from, a.pt_to)
    for d in (a.sheet, a.page, a.mp4):
        os.makedirs(d or HERE, exist_ok=True)
    if a.sheet:
        for nm in names:
            sheet(nm, *CLIPS[nm]()[:2], os.path.join(a.sheet, f'{nm}.png'))
            print('sheet', nm)
    from multiprocessing import get_context
    page, bad = [], []
    if a.page or a.mp4:
        with get_context('fork').Pool() as pool:             # a clip is recorded a second at a time, over all the cores
            jobs = [(nm, [pool.apply_async(_record, (nm, i, min(i + FPS, n), n if a.pops and 'grid' not in str(rest) else 0)) for i in range(0, n, FPS)])
                    for nm in names for dur, _, _, *rest in [CLIPS[nm]()] for n in [len(frames(dur))]]
            out = []
            for nm, parts in jobs:
                parts = [p.get() for p in parts]
                if parts[0][1]:
                    bad += _pops_of(nm, [p for _, p in parts])
                data = rig.join([d for d, _ in parts])
                out += [(f is _page, pool.apply_async(f, (nm, d, data))) for f, d in ((_page, a.page), (_mp4, a.mp4)) if d]
            done = [(is_page, r.get()) for is_page, r in out]
        page = [r for is_page, r in done if is_page]
    if a.page:
        open(os.path.join(a.page, 'index.html'), 'w').write(rig.player_page(page, 'Mascot lab: Rive-style rig in Motion Kit'))
    if a.pops:
        print('\n'.join(bad) if bad else 'pops: none')
        sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
