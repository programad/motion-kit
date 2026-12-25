"""Troupe: a varied cast grown whole and dressed by hand. Two little monsters (one-eyed Gloop and tall, furry Bramble), a
floating ghost (Wisp), a small child (Nina), a tall grown-up (Otto), a cat on four legs (Mimi) and a penguin (Tux).

Each one is forms in space (`motionkit.anatomy`): what is nearest is what is seen, so every one faces any direction, walks
and turns from the start, and a limb never jumps in front. What makes each a character is placed by hand on those forms:
faces, hair, horns, clothes, fur, whiskers, a beak. Their shades are soft (`Tube(soft=)`), as in Rive's feathered characters.

A pose is the kit's usual one (`timeline` channels), so the same acting works on all of them:
    yaw (which way it faces: 0 the lens, 90 screen right), t (seconds), walk (steps made), go (0 stands, 1 walks)
    body: dy (up is negative), rot (leans to its side), bend (leans forward), sx, sy (squash)
    head: rot (tilts), nod, turn (degrees, on its neck)
    arm_l, arm_r: up (degrees from hanging, out to the side; 180 is straight up), fwd (degrees toward the front),
                  bend (0 straight .. 1 folded), sw (a swing of the hand: a wave)
    feet: dy (off the ground in a hop)
    keys: blink, open, round (the mouth), smile (-1 sad .. 1 glad), brow (-1 cross .. 1 raised), eyes (-1..1 looks
          to its side), wide (surprise)

    c = troupe.Member('nina'); c.do('wave', 1.0); c.do('dance', 4.0, until=8.0); c.draw(cv, t, x, y, s)
    python examples/mascot-lab/troupe.py out/troupe          # the review sheets
    python examples/mascot-lab/troupe.py --check             # layers from every side, every action comes home
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..')))
from motionkit.anatomy import Plate, Tube, gait, grown, leg, mix, spot, step, swing, wrong_layers  # noqa: E402
from motionkit.drawn import oval, pen  # noqa: E402
from motionkit.turn import View, ramp  # noqa: E402
from motionkit import timeline as tl  # noqa: E402

SOFT = 16.0            # how far a shade's edge fades, in art units


def np3(*v):
    """a point in space that can be added to"""
    return np.array(v, float)


def wave(t, every, at=0.0):
    """a sine with a period of `every` seconds"""
    return math.sin(math.tau * (t / every + at))


def ch(p, part, key, default=0.0):
    """one channel of a pose"""
    return (p.get(part) or {}).get(key, default)


def _far(p, l, a, b, k=0.6):
    """a colour a little darker on the far side"""
    return mix(a, b, k * ramp(-View(p.get('yaw', 0.0)).depth(0.0, l), -14.0, 40.0))


def _scale(limb, sx, sy, ground=0.0):
    """a limb and all that grows out of it squashed or stretched about the ground (sx across, sy up)"""
    if isinstance(limb, Plate):
        limb.root = np.array([limb.root[0] * sx, limb.root[1] * sx, ground + (limb.root[2] - ground) * sy])
        limb.up = limb.up * (sx, sx, sy)
        limb.across = limb.across * (sx, sx, sy)
    else:
        limb.P = np.c_[limb.P[:, 0] * sx, limb.P[:, 1] * sx, ground + (limb.P[:, 2] - ground) * sy]
        limb.R = limb.R * math.sqrt(sx * sy)
    for k in limb.kids:
        _scale(k, sx, sy, ground)
    return limb


def _lift(limb, dy):
    """a limb and all that grows out of it moved up or down"""
    if isinstance(limb, Plate):
        limb.root = limb.root + (0, 0, dy)
    else:
        limb.P = limb.P + (0, 0, dy)
    for k in limb.kids:
        _lift(k, dy)
    return limb


# ------------------------------------------------------------------------------- faces, drawn on balls
def eye(h, r, around, above, w, ht, p, iris=None, lid='paper', lash=False, slit=False):
    """an eye on the ball (h, r): white w x ht, an iris (colour or None: a dark eye), a pupil that looks to the side with
    keys.eyes, a shine, and a lid that shuts with keys.blink and half-shuts when it smiles; keys.wide opens it"""
    k = p.get('keys') or {}
    wide = 1.0 + 0.18 * max(k.get('wide', 0.0), 0.0)
    w, ht = w * wide, ht * wide
    lx = 0.32 * w * max(min(k.get('eyes', 0.0), 1.0), -1.0)
    shut = min(max(k.get('blink', 0.0), 0.32 * max(k.get('smile', 0.0), 0.0) * (1.0 - max(k.get('wide', 0.0), 0.0))), 1.0)
    op = max(1.0 - shut, 0.04)
    out = [(oval(0, 0.45 * ht * shut, w, ht * op), 'paper', 1.0, None)]
    if iris:
        out.append((oval(lx, 0.06 * ht, 0.68 * w, 0.72 * ht), iris, 1.0, None))
        out.append((oval(lx, 0.06 * ht, 0.16 * w if slit else 0.36 * w, 0.62 * ht if slit else 0.38 * ht), 'pupil', 1.0, None))
    else:
        out.append((oval(lx, 0.05 * ht, 0.8 * w, 0.84 * ht), 'pupil', 1.0, None))
    out.append((oval(lx - 0.28 * w, -0.3 * ht, 0.2 * w, 0.2 * w), 'paper', 1.0, None))
    out.append((oval(lx + 0.22 * w, 0.32 * ht, 0.09 * w, 0.09 * w), 'paper', 0.8, None))
    y = 0.45 * ht * shut - ht * op                                    # the lid: the top of what is open, a soft curve over it
    out.append((pen([(-w - 6, y - 60, 0), (w + 6, y - 60, 0), (w + 6, y - 0.2 * ht, 0), (0, y + 1.5, None), (-w - 6, y - 0.2 * ht, 0)]), lid, 1.0, None))
    sp = spot(h, r, around, above, out, thick=3.0)
    k2 = ramp(shut, 0.45, 0.85)                                       # shut, it is a curved line: down for a blink, up for a laugh
    if k2 > 0.01 or lash:
        bow = (0.35 if k.get('smile', 0.0) > 0.5 else -0.25) * ht * k2
        ln = pen([(-w * 1.05, 0.45 * ht - bow * 0.2, 0), (0, 0.45 * ht + bow, None), (w * 1.05, 0.45 * ht - bow * 0.2, 0)], closed=False)
        if lash and k2 <= 0.01:
            ln = pen([(-w - 2, y + 1, 0), (0, y + 3, None), (w + 2, y + 1, 0)], closed=False)
        line = spot(h, r, around, above, [(ln, 'pupil', max(k2, 1.0 if lash else 0.0), max(2.6, 0.14 * w))], thick=3.5)
        return [sp, line]
    return [sp]


def brow(h, r, around, above, w, p, colour, side, thick=7.0):
    """a brow over an eye (side = 1 for the eye on screen right when it faces us): keys.brow lifts it (raised, surprised) or
    drops it and tips its inner end down (cross); a sad face lifts its inner end. At rest the inner end sits a touch high"""
    k = p.get('keys') or {}
    b, sad = k.get('brow', 0.0) + 0.8 * max(k.get('wide', 0.0), 0.0), max(-k.get('smile', 0.0), 0.0)
    lift = -12.0 * b
    d = 0.5 * (3.0 + 9.0 * min(b, 0.0) + 8.0 * sad)                   # how far the inner end is above the outer one
    yl, yr = lift + 3 - d * side, lift + 3 + d * side
    shape = pen([(-w, yl, thick * 0.5), (0, lift - 4, None), (w, yr, thick * 0.5),
                 (w - 2, yr + thick, thick * 0.5), (0, lift - 4 + thick, None), (-w + 2, yl + thick, thick * 0.5)])
    return spot(h, r, around, above, [(shape, colour, 1.0, None)], thick=4.0)


def mouth(h, r, above, w, p, lip='mouth', teeth=0, fang=False, around=0.0):
    """a mouth on the ball (h, r): keys.open opens it, keys.smile curves it, keys.round makes it an o. Closed it is a thick
    line; open, a dark shape with a tongue inside it (and teeth on top, for a monster)"""
    k = p.get('keys') or {}
    o, sm, rd = min(max(k.get('open', 0.0), 0.0), 1.2), max(min(k.get('smile', 0.0), 1.0), -1.0), min(max(k.get('round', 0.0), 0.0), 1.0)
    W = w * (1.0 - 0.45 * rd) * (1.0 + 0.1 * max(sm, 0.0))
    yc = -0.34 * sm * W * (1.0 - 0.5 * rd)                           # the corners rise when it smiles
    top = 0.06 * W * max(sm, 0.0) - 0.08 * W * o
    bot = 4.5 + o * 0.85 * W + max(sm, 0.0) * 0.32 * W * (0.4 + o) + rd * 0.3 * W * o
    shape = pen([(-W, yc, 2.5), (-0.5 * W, top + 0.3 * (yc - top), None), (0, top, None), (0.5 * W, top + 0.3 * (yc - top), None),
                 (W, yc, 2.5), (0.55 * W, 0.65 * bot + 0.35 * yc, None), (0, bot, None), (-0.55 * W, 0.65 * bot + 0.35 * yc, None)])
    out = [(shape, lip, 1.0, None), (oval(0, bot + 0.1 * W, 0.62 * W, 0.42 * W + 0.3 * o * W), 'tongue', 1.0, None)]
    for i in range(teeth):
        x = (-0.45 + 0.9 * (i + 0.5) / teeth) * W
        out.append((pen([(x - 0.16 * W, top - 6, 0), (x + 0.16 * W, top - 6, 0), (x + 0.12 * W, top + 0.22 * W, 3), (x - 0.12 * W, top + 0.22 * W, 3)]), 'paper', 1.0, None))
    if fang:
        for sg in (-1, 1):
            x = sg * 0.42 * W
            out.append((pen([(x - 0.12 * W, top - 8, 0), (x + 0.12 * W, top - 8, 0), (x, top + 0.3 * W + 0.15 * W * o, 2)]), 'paper', 1.0, None))
    return spot(h, r, around, above, out, thick=3.0)


def strokes(h, r, around, above, lines, colour, w=3.0, a=1.0):
    """short curved marks drawn on a ball (fur, stripes, stitches, toes): lines = [[(x, y), (x, y), (x, y)], ...]"""
    return spot(h, r, around, above, [(pen([(x, y, 0 if i in (0, len(ln) - 1) else None) for i, (x, y) in enumerate(ln)], closed=False), colour, a, w)
                                      for ln in lines], thick=3.5)


def tuft(root, d, long, r, colour, shade=None, bend=(0, 0, 0)):
    """a pointed lock of fur or feathers growing from root along d, bent a little by bend"""
    root, d, b = np.asarray(root, float), np.asarray(d, float), np.asarray(bend, float)
    d = d / (np.linalg.norm(d) or 1.0)
    return Tube([root, root + d * long * 0.55 + b * 0.5, root + d * long + b], (r, r * 0.6, max(r * 0.12, 1.5)), colour, soft=SOFT,
                under=(shade, 0.3) if shade else None)


def cheek(h, r, around, above, w, colour, a=0.55, p=None):
    """a soft blush on a ball: an expression, not make-up. It shows only as much as keys.blush says (a laugh, a cheer,
    shyness), so at rest a face has none"""
    k = ((p or {}).get('keys') or {}).get('blush', 0.0)
    if k <= 0.02:
        return spot(h, r, around, above, [(oval(0, 0, w, 0.62 * w), colour, 0.0, None)], thick=2.5)
    return spot(h, r, around, above, [(oval(0, 0, w, 0.62 * w), colour, min(k, 1.0) * a * 0.8, None)], thick=2.5)


# ------------------------------------------------------------------------------- arms and legs
def arm(p, side, shoulder, upper, lower, radii, colour, hand, hand_r, bands=(), soft=SOFT, mitten=True):
    """an arm from the shoulder (f, l, y) to a hand the pose places: arm_l / arm_r up, fwd, bend, sw (a wave). side = -1
    for the arm on screen left when it faces us. The elbow points back and out; a hand is a soft ball with a thumb"""
    name = 'arm_r' if side > 0 else 'arm_l'
    up = math.radians(ch(p, name, 'up') + 9.0)
    fwd = math.radians(ch(p, name, 'fwd') + 4.0)
    bend = min(max(ch(p, name, 'bend'), 0.0), 1.0)
    sw = math.radians(ch(p, name, 'sw'))
    d = np.array([math.sin(fwd) * math.cos(up * 0.5) ** 2 + 0.0, side * math.sin(up) * math.cos(fwd), math.cos(up) * math.cos(fwd)])
    d /= np.linalg.norm(d)
    reach = (upper + lower) * (0.995 - 0.5 * bend)
    hand_at = np.asarray(shoulder, float) + d * reach
    if sw:                                                             # a wave swings the hand about the elbow, side to side
        hand_at = hand_at + np.array([0.0, side * math.sin(sw), 0.0]) * lower * 0.8
    knee = (-0.8 + 0.6 * math.sin(fwd), side * (0.35 + 0.6 * math.sin(up)), 0.4 - 0.4 * math.sin(up))
    a = leg(shoulder, hand_at, upper, lower, knee, radii, colour, bands=bands, soft=soft)
    end = a.P[-1]
    out = d * 0.6 + np.array([0.0, side * 0.5, 0.0])
    kids = [Tube([end - d * 3, end + d * hand_r * 0.5], (hand_r, hand_r * 0.95), hand, soft=soft)]
    if mitten:
        kids.append(Tube([end + out * hand_r * 0.4 + (0, 0, -0.1 * hand_r), end + out * hand_r * 0.9 + d * hand_r * 0.2], (0.45 * hand_r, 0.4 * hand_r), hand, soft=soft))
    a.kids = kids
    return a


def shoulders(at, half, r_mid, r_end, colour, shade, arms, drop=7.0):
    """the slope from the base of the neck down to each arm: one form that is as thick as the chest in the middle and as
    thin as the arm at its ends, where the arms grow out (each arm's root is the end's centre, so no knob shows)"""
    at = np.asarray(at, float)
    return Tube([at + (0, -half, drop), at + (0, 0, -2), at + (0, half, drop)], (r_end, r_mid, r_end),
                colour, under=(shade, 0.2), soft=SOFT, kids=arms)


def shoulder_at(at, half, side, drop=7.0):
    """where an arm's root sits on shoulders(at, half): the end of the slope on that side"""
    return np.asarray(at, float) + (0, side * half, drop)


def legs(p, hip_y, hip_w, foot_w, upper, lower, radii, colour, shoe, shoe_r, bands=(), shoe_long=20.0, stride=60.0, lift=26.0, soft=SOFT, shade=None, shoe_shade=None, dress=None):
    """two legs from hips at height hip_y to feet on the ground: they step with walk and go, bend when the body sinks
    (body.dy) and leave the ground in a hop (feet.dy)"""
    out = []
    dy, fy = ch(p, 'body', 'dy'), ch(p, 'feet', 'dy')
    reach = (-hip_y - 1.4 * shoe_r) * 1.04                            # at rest the knee is a little bent, whatever the size
    upper, lower = reach * upper / (upper + lower), reach * lower / (upper + lower)
    for sg, ph in zip((-1, 1), gait(1)[0]):
        fx, up = (p.get('go', 0.0) * v for v in step(p.get('walk', 0.0) + ph, stride, lift))
        foot = np3(fx - 2, sg * foot_w, -shoe_r + up + fy)
        hip = np3(0, sg * hip_w, hip_y + dy)
        c = _far(p, sg * 30.0, colour, shade or colour, 0.5)
        sh = Tube([foot + (-0.3 * shoe_long, 0, 0), foot + (shoe_long, 0, 1.5)], (shoe_r, shoe_r * 0.95), shoe, soft=soft, under=(shoe_shade or shoe + '_shade', 0.25))
        if dress:                                                      # laces, soles, claws: whatever this one's feet wear
            sh.kids = list(dress(foot, sg, shoe_r, shoe_long))
        if up < 0:
            swing(sh, foot, -0.5 * up, 'l')
        out.append(leg(hip, foot + (0, 0, -0.4 * shoe_r), upper, lower, (1, 0.05 * sg, 0), radii, c, bands=bands, kids=[sh], soft=soft))
    return out


def lean(limb, p, about):
    """the body's lean, bend and the head's own turn applied to a limb about a point"""
    if ch(p, 'body', 'rot'):
        swing(limb, about, ch(p, 'body', 'rot'), 'f')
    if ch(p, 'body', 'bend'):
        swing(limb, about, ch(p, 'body', 'bend'), 'l')
    return limb


def turn_head(head, p, neck):
    """the head turned on its neck (head.turn), nodded (head.nod) and tipped (head.rot)"""
    if ch(p, 'head', 'nod'):
        swing(head, neck, ch(p, 'head', 'nod'), 'l')
    if ch(p, 'head', 'rot'):
        swing(head, neck, ch(p, 'head', 'rot'), 'f')
    if ch(p, 'head', 'turn'):
        swing(head, neck, ch(p, 'head', 'turn'), 'y')
    return head


def squash(body, p):
    """the whole squashed and stretched about the ground (body.sx, body.sy), and lifted in a hop (feet.dy)"""
    sx, sy = ch(p, 'body', 'sx', 1.0), ch(p, 'body', 'sy', 1.0)
    if abs(sx - 1.0) > 1e-4 or abs(sy - 1.0) > 1e-4:
        _scale(body, sx, sy)
    return body


# ------------------------------------------------------------------------------- the cast
def gloop(p):
    """a little one-eyed monster: a round body that is all head, a huge eye, two stubby horns, a wide mouth with two teeth,
    short legs on big round feet, stubby arms, spots on its back and a little tail"""
    t = p.get('t', 0.0)
    breath = 1.0 + 0.012 * wave(t, 3.2)
    dy = ch(p, 'body', 'dy')
    c = np3(0, 0, -118 + dy)
    kids = legs(p, -70, 30, 34, 34, 34, (22, 19, 17), 'gl', 'gl_shade', 21, shoe_long=14, stride=40, lift=22, shade='gl_shade', shoe_shade='gl_deep',
                dress=lambda f, sg, r, L: [Tube([f + (L + 2, a, 4), f + (L + 12, 1.3 * a, 9)], (6, 3.5), 'gl_horn', soft=SOFT) for a in (-11, 0, 11)])
    h = c
    face = eye(h, 96 * breath, 0, 16, 34, 36, p, iris='gl_iris', lid='gl') + [
            brow(h, 96 * breath, 0, 46, 24, p, 'gl_deep', 1, thick=8),
            mouth(h, 96 * breath, -22, 34, p, lip='mouth', teeth=2),
            cheek(h, 96 * breath, 46, -8, 15, 'gl_cheek', p=p), cheek(h, 96 * breath, -46, -8, 15, 'gl_cheek', p=p)]
    horns = [Tube([h + (-6, sg * 44, -70), h + (-10, sg * 62, -104), h + (-4, sg * 66, -126)], (17, 12, 6), 'gl_horn', bands=[(0.3, 0.42, 'gl_horn_ring')], soft=SOFT) for sg in (-1, 1)]
    spots = [spot(h, 96 * breath, az, el, [(oval(0, 0, rr, 0.8 * rr), 'gl_spot', 1.0, None)], thick=3.0) for az, el, rr in
             ((150, 40, 16), (-150, 30, 12), (180, 0, 18), (120, -20, 10), (-120, 10, 14), (165, 62, 9))]
    tail = Tube([h + (-80, 0, 50), h + (-112, 0, 50), h + (-128, 0, 28)], (14, 9, 7), 'gl', soft=SOFT, under=('gl_shade', 0.3),
                kids=[tuft(h + (-128, 0, 28), (-0.3, 0, -1), 18, 8, 'gl_deep')])
    hair = [tuft(h + (-4, l, -92), (0.15 * l / 12, l / 30, -1), 34 - abs(l) * 0.4, 9, 'gl_deep', bend=(8, 0, 0)) for l in (-12, 0, 12)]
    freckles = [spot(h, 96 * breath, sg * az, el, [(oval(0, 0, 3, 3), 'gl_deep', 0.7, None)], thick=3.0) for sg in (-1, 1) for az, el in ((30, -2), (36, 4), (40, -5))]
    belly = spot(h, 96 * breath, 0, -48, [(oval(0, 0, 44, 26), 'gl_light', 0.8, None)] + [(pen([(x, -8, 0), (x, 0, None), (x, 8, 0)], closed=False), 'gl_shade', 0.6, 2.5) for x in (-18, 0, 18)], thick=2.5)
    arms = [arm(p, sg, h + (6, sg * 82, 12), 30, 30, (15, 13, 12), 'gl', 'gl', 14) for sg in (-1, 1)]
    body = Tube([c + (0, 0, 10), c], (92 * breath, 96 * breath), 'gl', under=('gl_shade', 0.3), gloss=('gl_light', 0.55), soft=SOFT,
                kids=horns + hair + arms + [tail, belly] + face + spots + freckles)
    lean(body, p, np3(0, 0, -30))
    root = Tube([np3(0, 0, -64 + dy), np3(0, 0, -70 + dy)], (40, 40), 'gl', soft=SOFT, under=('gl_shade', 0.3), kids=kids + [body])
    return squash(root, p)


def bramble(p):
    """a tall, shaggy monster: a pear of a body, arms that hang to its knees, short legs, curled horns, tufts of fur on its head
    and shoulders, two small eyes close together, a wide mouth with fangs and a pale belly"""
    t = p.get('t', 0.0)
    breath = 1.0 + 0.014 * wave(t, 3.6)
    dy = ch(p, 'body', 'dy')
    kids = legs(p, -96, 38, 44, 50, 48, (30, 26, 22), 'br', 'br_shade', 24, shoe_shade='br_dark', shoe_long=24, stride=64, lift=26, shade='br_shade',
                dress=lambda f, sg, r, L: [Tube([f + (L + 4, a, 6), f + (L + 18, 1.2 * a, 14)], (6, 2.5), 'br_horn', soft=SOFT) for a in (-14, 0, 14)])
    hip = np3(0, 0, -112 + dy)
    torso_pts = [hip + (0, 0, 0), hip + (2, 0, -110 * breath), hip + (4, 0, -220)]
    h = hip + (6, 0, -262)
    arms = [arm(p, sg, hip + (0, sg * 78, -190), 84, 84, (28, 22, 20), 'br', 'br_dark', 22) for sg in (-1, 1)]
    for a in arms:                                                     # shaggy fur where the arm bends, and claws on the hand
        elbow, hand = a.P[len(a.P) // 2], a.P[-1]
        a.kids += [tuft(elbow + (-6, 0, 0), (-0.7, 0.3 * np.sign(elbow[1]), 0.5), 30, 13, 'br', 'br_shade'),
                   tuft(elbow + (-4, 0, 10), (-0.6, 0.5 * np.sign(elbow[1]), 0.8), 24, 10, 'br', 'br_shade')]
        a.kids += [Tube([hand + (10, k, 12), hand + (16, 1.2 * k, 26)], (5, 2), 'br_horn', soft=SOFT) for k in (-9, 0, 9)]
    tufts = [Tube([h + (f, l, -40), h + (f * 1.1, l * 1.25, -86), h + (f * 1.2 + 6, l * 1.4, -100)], (16, 10, 3), 'br', soft=SOFT, under=('br_shade', 0.3))
             for f, l in ((10, -14), (-6, 8), (-22, -4), (4, 26))]
    horns = [Tube([h + (-10, sg * 50, -42), h + (-8, sg * 84, -66), h + (6, sg * 96, -96), h + (24, sg * 86, -110)], (16, 13, 9, 5), 'br_horn',
                  bands=[(0.25, 0.32, 'br_horn_ring'), (0.5, 0.57, 'br_horn_ring')], soft=SOFT) for sg in (-1, 1)]
    face = [q for sg in (-1, 1) for q in eye(h, 70, sg * 20, 10, 15, 17, p, iris='br_iris', lid='br')]
    face += [brow(h, 70, sg * 22, 34, 14, p, 'br_dark', sg, thick=8) for sg in (-1, 1)]
    face += [mouth(h, 70, -26, 30, p, lip='mouth', fang=True), spot(h, 70, 0, -6, [(oval(0, 0, 10, 7), 'br_dark', 1.0, None)], thick=3.0)]
    ears = [Tube([h + (-8, sg * 60, -6), h + (-12, sg * 86, -10), h + (-14, sg * 104, -22)], (16, 10, 3), 'br', soft=SOFT, under=('br_shade', 0.4)) for sg in (-1, 1)]
    head = Tube([h + (-4, 0, 6), h], (64, 70), 'br', under=('br_shade', 0.3), gloss=('br_light', 0.4), soft=SOFT, kids=tufts + horns + ears + face)
    turn_head(head, p, h + (-10, 0, 50))
    shag = [Tube([hip + (14, sg * 56, -206), hip + (20, sg * 92, -196), hip + (16, sg * 104, -176)], (20, 12, 4), 'br', soft=SOFT, under=('br_shade', 0.4)) for sg in (-1, 1)]
    torso = Tube(torso_pts, (66, 74 * breath, 68), 'br', under=('br_shade', 0.3), soft=SOFT, kids=arms + shag + [head])
    torso.kids.append(spot(hip + (2, 0, -100), 72, 0, 4, [(oval(0, 0, 42, 66), 'br_belly', 1.0, None)] +
                           [(pen([(x - 4, y - 8, 0), (x, y, None), (x + 3, y + 8, 0)], closed=False), 'br_light', 0.9, 3.0)
                            for x, y in ((-18, -34), (6, -40), (-6, -12), (18, -14), (-20, 12), (4, 16), (18, 40), (-8, 42))], thick=3.0))
    torso.kids += [strokes(hip + (2, 0, -110), 72, sg * az, el, [[(-4, -12), (2, 0), (-2, 12)], [(8, -6), (12, 6), (8, 16)]], 'br_shade', 3.5, 0.9)
                   for sg in (-1, 1) for az, el in ((70, 20), (80, -20), (120, 5), (150, 30))]
    torso.kids += [tuft(hip + (-50, 0, -40 - 40 * i), (-1, 0, 0.4), 24, 12, 'br', 'br_shade') for i in range(3)]
    lean(torso, p, hip)
    root = Tube([hip + (0, 0, 10), hip], (58, 62), 'br', soft=SOFT, under=('br_shade', 0.3), kids=kids + [torso])
    return squash(root, p)


def wisp(p):
    """a little ghost that floats: no legs, a body that narrows to a curling tail that trails the way it moves, tiny arms,
    a round face with big dark eyes and pink cheeks"""
    t = p.get('t', 0.0)
    fl = -14.0 * (0.5 + 0.5 * wave(t, 2.4)) + ch(p, 'body', 'dy') + ch(p, 'feet', 'dy')
    trail = 22.0 * wave(t, 2.4, 0.3) + 30.0 * p.get('go', 0.0)
    h = np3(0, 0, -230 + fl)
    tail = [h + (0, 0, 40), h + (-10, 0, 96), h + (-34 - 0.3 * trail, 0.4 * trail, 136), h + (-70 - trail, 0.9 * trail, 150), h + (-92 - trail, 1.3 * trail, 132)]
    face = [q for sg in (-1, 1) for q in eye(h, 78, sg * 26, 10, 14, 19, p, lid='ws')]
    face += [mouth(h, 78, -16, 15, p), cheek(h, 78, 42, -4, 13, 'ws_cheek', 0.7, p=p), cheek(h, 78, -42, -4, 13, 'ws_cheek', 0.7, p=p)]
    arms = [arm(p, sg, h + (6, sg * 60, 42), 24, 24, (12, 10, 9), 'ws', 'ws', 11, mitten=False) for sg in (-1, 1)]
    curl = Tube([h + (-2, 0, -74), h + (-4, 6, -98), h + (6, 12, -108)], (11, 7, 4), 'ws', soft=SOFT)
    end = tail[-2]
    wisps = [Tube([tail[1] + (-30, 40 * k, 20), tail[1] + (-50 - 0.3 * trail, 62 * k + 0.3 * trail, 46), tail[1] + (-58 - 0.5 * trail, 70 * k + 0.5 * trail, 64 - 8 * abs(k))],
                  (24, 15, 4), 'ws', soft=SOFT, under=('ws_shade', 0.2)) for k in (-1, 1)]
    body = Tube(tail, (72, 66, 46, 26, 10), 'ws', soft=SOFT, kids=wisps)
    swirl = [strokes(h, 78, az, el, [[(-10, 6), (-4, -6), (8, -6), (10, 4), (2, 8)]], 'ws_cheek', 3.0, 0.45) for az, el in ((60, 30), (-150, 20), (130, -10))]
    head = Tube([h + (0, 0, 10), h], (72, 78), 'ws', under=('ws_shade', 0.16), gloss=('paper', 0.6), soft=SOFT, kids=face + swirl + arms + [curl, body])
    lean(head, p, h + (0, 0, 60))
    return squash(head, p)


def nina(p):
    """a small child: a big head with two puffs of curly hair and a fringe, a yellow T-shirt, blue shorts, white socks and
    red trainers, round cheeks"""
    t = p.get('t', 0.0)
    dy = ch(p, 'body', 'dy')
    breath = 1.0 + 0.012 * wave(t, 3.0)
    kids = legs(p, -98, 20, 24, 38, 36, (16, 13, 12), 'ni_skin', 'ni_shoe', 15, bands=[(0.0, 0.3, 'ni_shorts'), (0.3, 0.36, 'ni_shorts_shade'), (0.78, 1.0, 'paper')],
                shoe_long=18, stride=48, lift=24, shade='ni_skin_shade',
                dress=lambda f, sg, r, L: [Tube([f + (-0.3 * L, 0, r * 0.62), f + (L + 2, 0, r * 0.62)], (r * 0.5, r * 0.45), 'paper', soft=SOFT),
                                           strokes(f + (L * 0.4, 0, -2), r, 20, 70, [[(-7, -4), (0, 0), (7, -4)], [(-7, 4), (0, 8), (7, 4)]], 'paper', 2.2)])
    hip = np3(0, 0, -106 + dy)
    torso_pts = [hip, hip + (1, 0, -50 * breath), hip + (2, 0, -92)]
    top = hip + (1, 0, -84)
    arms = [arm(p, sg, shoulder_at(top, 34, sg), 44, 40, (15, 12, 11), 'ni_skin', 'ni_skin', 13, bands=[(0.0, 0.34, 'ni_shirt')]) for sg in (-1, 1)]
    yoke = shoulders(top, 34, 30, 15, 'ni_shirt', 'ni_shirt_shade', arms)
    h = hip + (4, 0, -176)
    hair_back = Tube([h + (-18, 0, -10), h + (-20, 0, -8)], (78, 80), 'ni_hair', soft=SOFT, under=('ni_hair_shade', 0.25))
    puffs = [Tube([h + (-12, sg * 62, -58), h + (-18, sg * 76, -66)], (34, 36), 'ni_hair', soft=SOFT, under=('ni_hair_shade', 0.3), gloss=('ni_hair_light', 0.5),
                  kids=[strokes(h + (-18, sg * 76, -66), 36, sg * 60 + az, el, [[(-8, -2), (-2, -8), (6, -6), (6, 2)]], 'ni_hair_light', 3.0, 0.8)
                        for az, el in ((0, 20), (30, -10), (-30, 30), (60, 40))]) for sg in (-1, 1)]
    ties = [Tube([h + (-8, sg * 52, -40), h + (-10, sg * 56, -46)], (11, 10), 'ni_shoe', soft=SOFT, under=('ni_shoe_shade', 0.3), gloss=('paper', 0.4)) for sg in (-1, 1)]
    freckles = [spot(h, 80, sg * az, el, [(oval(0, 0, 2.4, 2.4), 'ni_skin_shade', 0.9, None)], thick=3.0) for sg in (-1, 1) for az, el in ((36, -14), (42, -9), (47, -15))]
    fringe = spot(h, 80, 0, 50, [(pen([(-62, 8, 10), (-30, -24, None), (30, -24, None), (62, 8, 10), (34, 2, None), (12, 18, 6), (-6, 4, None), (-30, 16, 6)]), 'ni_hair', 1.0, None)], thick=6.0)
    face = [q for sg in (-1, 1) for q in eye(h, 80, sg * 30, 2, 12, 15, p, lid='ni_skin', lash=True)]
    face += [brow(h, 80, sg * 30, 27, 11, p, 'ni_hair', sg, thick=5) for sg in (-1, 1)]
    face += [mouth(h, 80, -26, 18, p), cheek(h, 80, 44, -12, 14, 'ni_cheek', 0.6, p=p), cheek(h, 80, -44, -12, 14, 'ni_cheek', 0.6, p=p),
             spot(h, 80, 0, -10, [(oval(0, 0, 6, 4.5), 'ni_skin_shade', 1.0, None)], thick=3.0)]
    ears = [Tube([h + (-6, sg * 74, 4), h + (-6, sg * 84, 6)], (14, 13), 'ni_skin', soft=SOFT, under=('ni_skin_shade', 0.3)) for sg in (-1, 1)]
    head = Tube([h + (2, 0, 8), h], (74, 78), 'ni_skin', under=('ni_skin_shade', 0.28), gloss=('ni_skin_light', 0.4), soft=SOFT,
                kids=[hair_back, fringe] + puffs + ties + ears + face + freckles)
    turn_head(head, p, h + (-6, 0, 66))
    neck = Tube([hip + (2, 0, -86), hip + (3, 0, -104)], (16, 16), 'ni_skin', soft=SOFT, under=('ni_skin_shade', 0.5), kids=[head])
    star = spot(hip + (1, 0, -50), 40, 0, 0, [(pen([(18 * math.sin(a) * (1 if i % 2 == 0 else 0.45), -18 * math.cos(a) * (1 if i % 2 == 0 else 0.45), 2)
                                                   for i, a in enumerate(np.linspace(0, math.tau, 10, endpoint=False))]), 'paper', 1.0, None)], thick=3.0)
    neckline = strokes(hip + (2, 0, -92), 36, 0, 30, [[(-16, -4), (0, 6), (16, -4)]], 'ni_shirt_shade', 4.0)
    torso = Tube(torso_pts, (38, 40 * breath, 36), 'ni_shirt', under=('ni_shirt_shade', 0.3), soft=SOFT, kids=[yoke, neck, star, neckline],
                 bands=[(0.0, 0.22, 'ni_shorts')])
    lean(torso, p, hip)
    root = Tube([hip + (0, 0, 6), hip], (36, 37), 'ni_shorts', soft=SOFT, under=('ni_shorts_shade', 0.3), kids=kids + [torso])
    return squash(root, p)


def otto(p):
    """a tall, thin grown-up: long legs in jeans, a teal jumper, a long neck, a small head with a beard, round glasses and an
    orange beanie with a bobble"""
    t = p.get('t', 0.0)
    dy = ch(p, 'body', 'dy')
    breath = 1.0 + 0.01 * wave(t, 3.8)
    kids = legs(p, -226, 24, 28, 118, 116, (24, 18, 14), 'ot_jeans', 'ot_shoe', 15, shoe_long=26, stride=110, lift=34, shade='ot_jeans_shade',
                bands=[(0.92, 1.0, 'ot_jeans_shade')],
                dress=lambda f, sg, r, L: [Tube([f + (-0.3 * L, 0, r * 0.7), f + (L + 2, 0, r * 0.7)], (r * 0.45, r * 0.4), 'paper', soft=SOFT),
                                           strokes(f + (L * 0.3, 0, -2), r, 15, 70, [[(-6, -6), (0, -3), (6, -6)], [(-6, 1), (0, 4), (6, 1)]], 'paper', 2.0)])
    hip = np3(0, 0, -236 + dy)
    torso_pts = [hip, hip + (2, 0, -74 * breath), hip + (4, 0, -156)]
    top = hip + (3, 0, -148)
    arms = [arm(p, sg, shoulder_at(top, 42, sg), 88, 84, (16, 12, 11), 'ot_sweater', 'ot_skin', 13, bands=[(0.86, 1.0, 'ot_sweater_shade')]) for sg in (-1, 1)]
    yoke = shoulders(top, 42, 34, 16, 'ot_sweater', 'ot_sweater_shade', arms)
    h = hip + (8, 0, -244)
    face = [q for sg in (-1, 1) for q in eye(h, 50, sg * 25, 6, 8, 9, p, lid='ot_skin')]
    glasses = [spot(h, 50, sg * 25, 6, [(oval(0, 0, 16, 15), 'paper', 0.18, None), (oval(0, 0, 16, 15), 'ot_glass', 1.0, 3.2)], thick=9.0) for sg in (-1, 1)]
    bridge = spot(h, 50, 0, 8, [(pen([(-7, 0, 0), (0, -3, None), (7, 0, 0)], closed=False), 'ot_glass', 1.0, 3.0)], thick=9.0)
    face += [brow(h, 50, sg * 25, 30, 10, p, 'ot_hair', sg, thick=5) for sg in (-1, 1)]
    nose = Tube([h + (40, 0, 2), h + (54, 0, 10)], (9, 8), 'ot_skin', soft=SOFT, under=('ot_skin_shade', 0.35))
    beard = Tube([h + (24, -22, 36), h + (36, 0, 46), h + (24, 22, 36)], (8, 12, 8), 'ot_hair', soft=SOFT, under=('ot_hair_shade', 0.3))
    ribs = strokes(h + (-6, 0, -26), 49, 0, -20, [[(x, -6), (x, 0), (x, 8)] for x in range(-40, 41, 10)], 'ot_hat_shade', 3.0, 0.9)
    back_hair = Tube([h + (-30, 0, 6), h + (-26, 0, 20)], (34, 30), 'ot_hair', soft=SOFT, under=('ot_hair_shade', 0.3))
    burns = [Tube([h + (4, sg * 46, -2), h + (10, sg * 42, 24), h + (22, sg * 30, 38)], (7, 7, 6), 'ot_hair', soft=SOFT) for sg in (-1, 1)]
    mth = mouth(h, 52, -20, 12, p, lip='mouth')
    hat = Tube([h + (-6, 0, -26), h + (-10, 0, -44)], (49, 44), 'ot_hat', soft=SOFT, under=('ot_hat_shade', 0.3), gloss=('ot_hat_light', 0.4),
               kids=[strokes(h + (-8, 0, -36), 47, az, 40, [[(0, -10), (0, 0), (0, 10)]], 'ot_hat_shade', 3.0, 0.6) for az in range(-150, 181, 30)] + [Tube([h + (-12, 0, -88)], 15, 'ot_hat_light', soft=SOFT, under=('ot_hat', 0.3))])
    brim = Tube([h + (49 * math.cos(v) - 4, 50 * math.sin(v), -18 + 4 * math.cos(v)) for v in np.linspace(0, math.tau, 13)],
                10.0, 'ot_hat_shade', soft=SOFT)
    ears = [Tube([h + (-6, sg * 48, 6), h + (-8, sg * 56, 8)], (10, 9), 'ot_skin', soft=SOFT, under=('ot_skin_shade', 0.3)) for sg in (-1, 1)]
    head = Tube([h + (2, 0, 10), h], (46, 50), 'ot_skin', under=('ot_skin_shade', 0.28), gloss=('ot_skin_light', 0.35), soft=SOFT,
                kids=[hat, brim, nose, beard, mth, bridge, back_hair] + burns + ears + face + glasses)
    turn_head(head, p, h + (-4, 0, 60))
    neck = Tube([hip + (4, 0, -150), hip + (6, 0, -190)], (15, 14), 'ot_skin', soft=SOFT, under=('ot_skin_shade', 0.5), kids=[head])
    collar = Tube([hip + (4, 0, -148), hip + (5, 0, -162)], (26, 22), 'ot_sweater_shade', soft=SOFT, kids=[])
    pack = Tube([hip + (-42, 0, -60), hip + (-50, 0, -120)], (34, 36), 'ot_hat', soft=SOFT, under=('ot_hat_shade', 0.3), gloss=('ot_hat_light', 0.3),
                kids=[Tube([hip + (-70, 0, -60), hip + (-76, 0, -96)], (18, 18), 'ot_hat_shade', soft=SOFT, under=('ot_jeans_shade', 0.2))])
    straps = [Tube([hip + (-20, sg * 30, -140), hip + (30, sg * 30, -138), hip + (36, sg * 26, -90), hip + (20, sg * 28, -50), hip + (-20, sg * 30, -48)],
                   (5, 5, 5, 5, 5), 'ot_hat_shade', soft=SOFT) for sg in (-1, 1)]
    stripe = Tube([hip + (2, 0, -96), hip + (3, 0, -112)], (39.5, 39.5), 'paper', soft=SOFT, under=('ot_sweater_shade', 0.25))
    torso = Tube(torso_pts, (34, 36 * breath, 40), 'ot_sweater', under=('ot_sweater_shade', 0.3), gloss=('ot_sweater_light', 0.35), soft=SOFT,
                 kids=[yoke, collar, neck, pack, stripe] + straps, bands=[(0.0, 0.12, 'ot_sweater_shade')])
    lean(torso, p, hip)
    root = Tube([hip + (0, 0, 6), hip], (30, 30), 'ot_jeans', soft=SOFT, under=('ot_jeans_shade', 0.3), kids=kids + [torso])
    return squash(root, p)


def mimi(p):
    """a round cat on four legs in white socks: a big head with tall ears, green eyes with slit pupils, whiskers, a pink nose and
    a tail that stands up and curls. arm_r lifts a front paw (a wave)"""
    t, go = p.get('t', 0.0), p.get('go', 0.0)
    dy = ch(p, 'body', 'dy')
    bob = -3.0 * go * abs(wave(p.get('walk', 0.0), 1.0)) + 1.2 * wave(t, 2.8) + dy
    kids = []
    pairs = gait(2)
    for (hip_f, foot_f, bend, front), pair in zip(((40, 42, (-1, 0, 0), True), (-42, -48, (1, 0, 0), False)), pairs):
        for sg, ph in zip((-1, 1), pair):
            fx, up = (go * v for v in step(p.get('walk', 0.0) + ph, 56.0, 22.0))
            if front:
                name = 'arm_r' if sg > 0 else 'arm_l'
                lift = min(max(ch(p, name, 'up') / 150.0, 0.0), 1.2)
                fx += 30 * lift + 8 * math.sin(math.radians(ch(p, name, 'sw'))) * lift
                up -= 70 * lift
            foot = np3(foot_f + fx, sg * 24, -11 + up + ch(p, 'feet', 'dy'))
            col = _far(p, sg * 30.0, 'mi', 'mi_shade')
            paw = Tube([foot, foot + (12, 0, 1)], (12, 11.5), 'paper', soft=SOFT, under=('mi_cream_shade', 0.3),
                       kids=[strokes(foot + (12, 0, 1), 11.5, 0, 25, [[(x, -6), (x, 0), (x * 1.1, 5)] for x in (-4, 4)], 'mi_cream_shade', 2.0)])
            kids.append(leg((hip_f, sg * 22, -86 + bob), foot, 42.0, 42.0, bend, (20, 15, 12), col, bands=[(0.8, 1.0, 'paper')], kids=[paw], soft=SOFT))
    h = np3(70, 0, -176 + bob)
    k = p.get('keys') or {}
    ears = [Tube([h + (-8, sg * 34, -48), h + (-10, sg * 46, -80), h + (-8, sg * 50, -100)], (24, 14, 3), 'mi', soft=SOFT, under=('mi_shade', 0.3),
                 kids=[Plate(h + (4, sg * 38, -62), (-0.12, sg * 0.25, -0.95), (0, 1, 0), [(pen([(-11, 8, 6), (11, 8, 6), (1, -26, 3)]), 'mi_ear', 1.0, None)], thick=3.0, flush=True)]) for sg in (-1, 1)]
    face = [q for sg in (-1, 1) for q in eye(h, 64, sg * 30, 8, 14, 16, p, iris='mi_iris', lid='mi', slit=True)]
    face.append(strokes(h, 64, 0, 44, [[(-14, -10), (-12, 2), (-9, 10)], [(0, -14), (0, 0), (0, 10)], [(14, -10), (12, 2), (9, 10)]], 'mi_dark', 5.0, 0.8))
    face += [strokes(h, 64, sg * 62, 14, [[(-6 * sg, -8), (4 * sg, -2), (12 * sg, 0)], [(-8 * sg, 4), (4 * sg, 6), (12 * sg, 10)]], 'mi_dark', 4.0, 0.7) for sg in (-1, 1)]
    fluff = [tuft(h + (-4, sg * 52, 22), (-0.2, sg * 1.0, 0.25), 30, 15, 'mi', 'mi_shade', (0, 0, 4)) for sg in (-1, 1)]
    fluff += [tuft(h + (-6, sg * 46, 36), (-0.1, sg * 0.9, 0.6), 24, 11, 'mi', 'mi_shade') for sg in (-1, 1)]
    muzzle = [Tube([h + (50, sg * 12, 18), h + (58, sg * 14, 20)], (17, 15), 'mi_cream', soft=SOFT, under=('mi_cream_shade', 0.3)) for sg in (-1, 1)]
    nose = spot(h, 64, 0, -4, [(pen([(-8, -3, 3), (8, -3, 3), (0, 6, 3)]), 'mi_nose', 1.0, None)], thick=10.0)
    whisk = [spot(h, 64, sg * 34, -12, [(pen([(0, 0, 0), (sg * 30, -6 + 7 * j, None), (sg * 56, -10 + 14 * j, 0)], closed=False), 'mi_dark', 0.8, 2.4) for j in range(3)], thick=12.0) for sg in (-1, 1)]
    mth = mouth(h, 64, -22, 12, p)
    head = Tube([h + (-6, 0, 0), h], (62, 64), 'mi', under=('mi_shade', 0.3), gloss=('mi_light', 0.4), soft=SOFT,
                kids=ears + fluff + muzzle + [nose, mth] + face + whisk + [cheek(h, 64, 44, -14, 12, 'mi_ear', 0.5, p=p), cheek(h, 64, -44, -14, 12, 'mi_ear', 0.5, p=p)])
    turn_head(head, p, h + (-30, 0, 40))
    s = 18.0 * wave(t, 2.2) + 20.0 * k.get('wag', 0.0) * wave(t, 0.5)
    tail = Tube([(-60, 0, -110 + bob), (-92, 0.2 * s, -140 + bob), (-104, 0.6 * s, -200 + bob), (-90 + 0.3 * s, s, -236 + bob), (-70 + 0.4 * s, 1.1 * s, -238 + bob)],
                (14, 13, 12, 11, 9), 'mi', soft=SOFT, under=('mi_shade', 0.3), bands=[(0.3, 0.38, 'mi_dark'), (0.52, 0.6, 'mi_dark'), (0.82, 1.0, 'mi_dark')])
    stripes = [spot((0, 0, -112 + bob), 54, 180 + az, el, [(oval(0, 0, 9, 22), 'mi_dark', 0.5, None)], thick=3.0) for az, el in ((0, 50), (30, 40), (-30, 40))]
    stripes += [spot((-20, 0, -110 + bob), 54, sg * az, el, [(pen([(-5, -20, 0), (0, 0, None), (-3, 20, 0)], closed=False), 'mi_dark', 0.55, 7.0)], thick=3.0)
                for sg in (-1, 1) for az, el in ((100, 30), (122, 24), (144, 30))]
    neck_at = np3(68, 0, -118 + bob)
    ring = [neck_at + (42 * math.cos(u), 46 * math.sin(u), 4 * math.cos(u)) for u in np.linspace(0, math.tau, 17)]
    collar = Tube(ring, 9.0, 'tx_scarf', soft=SOFT, under=('tx_scarf_shade', 0.3),
                  kids=[Tube([neck_at + (46, 0, 8), neck_at + (48, 0, 16)], (10, 10), 'br_iris', soft=SOFT, under=('accent_dark', 0.3), gloss=('paper', 0.5))])
    chest = Tube([np3(70, 0, -96 + bob), np3(78, 0, -110 + bob)], (30, 28), 'mi_cream', soft=SOFT, under=('mi_cream_shade', 0.3),
                 kids=[tuft(np3(96, sg * 12, -100 + bob), (0.45, sg * 0.35, 1.0), 22, 10, 'mi_cream', 'mi_cream_shade') for sg in (-1, 0, 1)])
    body = Tube([(-50, 0, -104 + bob), (0, 0, -110 + bob), (44, 0, -118 + bob)], (50, 54, 52), 'mi', under=('mi_cream', 0.34, (0.5, 0)), soft=SOFT,
                kids=kids + [tail, chest, collar, head] + stripes)
    lean(body, p, np3(0, 0, -20))
    return squash(body, p)


def tux(p):
    """a penguin: one egg of a body with a white front and a white mask round its eyes, flippers for arms, an orange beak that
    opens to talk, orange feet that stick out in front, a red scarf with a loose end"""
    t = p.get('t', 0.0)
    dy = ch(p, 'body', 'dy')
    breath = 1.0 + 0.012 * wave(t, 3.4)
    go = p.get('go', 0.0)
    wob = 7.0 * go * wave(p.get('walk', 0.0), 1.0)
    feet = []
    for sg, ph in zip((-1, 1), gait(1)[0]):
        fx, up = (go * v for v in step(p.get('walk', 0.0) + ph, 30.0, 14.0))
        foot = np3(fx + 34, sg * 30, -9 + up + ch(p, 'feet', 'dy'))
        feet.append(Tube([foot + (-20, 0, -6), foot + (4, sg * 3, 0)], (11, 12), 'tx_beak', soft=SOFT, under=('tx_beak_shade', 0.3),
                         kids=[Tube([foot + (4, sg * 3, 0), foot + (30, sg * 3 + a, 2)], (10, 6), 'tx_beak', soft=SOFT, under=('tx_beak_shade', 0.3)) for a in (-12, 0, 12)]))
    c = np3(0, 0, -150 + dy)
    h = c + (6, 0, -96)
    k = p.get('keys') or {}
    o = min(max(k.get('open', 0.0), 0.0), 1.0)
    mask = spot(h, 60, 0, 10, [(pen([(-46, 6, None), (-30, -28, None), (0, -14, None), (30, -28, None), (46, 6, None), (24, 34, None), (-24, 34, None)]), 'tx_belly', 1.0, None)], thick=1.5)
    face = [mask] + [q for sg in (-1, 1) for q in eye(h, 60, sg * 24, 12, 11, 13, p, lid='tx_belly')]
    face += [cheek(h, 60, sg * 42, -10, 11, 'tx_cheek', 0.6, p=p) for sg in (-1, 1)]
    face += [brow(h, 60, sg * 24, 36, 10, p, 'tx_shade', sg, thick=5) for sg in (-1, 1)]
    beak = [Tube([h + (46, 0, -6), h + (68, 0, -2 - 2 * o), h + (84, 0, 4 - 6 * o)], (15, 10, 3), 'tx_beak', soft=SOFT, rank=2),
            Tube([h + (44, 0, 6), h + (62, 0, 10 + 12 * o), h + (72, 0, 12 + 18 * o)], (11, 7, 3), 'tx_beak_shade', soft=SOFT, rank=1)]
    arms = []
    for sg in (-1, 1):                                                 # a flipper: a flat paddle that hangs from the shoulder
        name = 'arm_r' if sg > 0 else 'arm_l'
        up = ch(p, name, 'up') + 14.0 + 10.0 * go * wave(p.get('walk', 0.0), 1.0) * sg
        a, fw = math.radians(up), math.radians(ch(p, name, 'fwd'))
        dn = np.array([0.5 * math.sin(fw), sg * math.sin(a), math.cos(a)])
        sw = math.radians(ch(p, name, 'sw'))
        dn = dn / np.linalg.norm(dn) + np.array([0.6 * math.sin(sw), 0.0, 0.0])
        dn /= np.linalg.norm(dn)
        sh = c + (-2, sg * 70, -44)
        arms.append(Tube([sh, sh + dn * 44, sh + dn * 86], (17, 15, 6), 'tx', soft=SOFT, under=('tx_shade', 0.35), bands=[(0.75, 1.0, 'tx_shade')]))
    belly = spot(c + (0, 0, 10), 82, 0, -4, [(oval(0, 0, 50, 78), 'tx_belly', 1.0, None), (oval(28, 30, 40, 70), 'mi_cream_shade', 0.5, None)], thick=3.0)
    ring = [c + (68 * math.cos(u), 68 * math.sin(u), -52 - 4 * math.cos(u)) for u in np.linspace(0, math.tau, 13)]
    scarf = Tube(ring, 15, 'tx_scarf', soft=SOFT, under=('tx_scarf_shade', 0.3), bands=[(i / 12 + 0.02, i / 12 + 0.05, 'paper') for i in range(12)])
    crest = [tuft(h + (-6, l, -56), (0.2 + 0.02 * l, l / 40, -1), 26 - abs(l) * 0.3, 8, 'tx', 'tx_shade', bend=(10, 0, 0)) for l in (-8, 0, 8)]
    chevrons = spot(c + (0, 0, 10), 82, 0, -14, [(pen([(-12, y, 0), (0, y + 6, None), (12, y, 0)], closed=False), 'mi_cream_shade', 0.9, 3.0) for y in (-10, 6, 22)], thick=4.0)
    flap = Tube([c + (52, 34, -50), c + (64, 40, -16), c + (64, 42 + 4 * wave(t, 2.0), 8)], (14, 13, 11), 'tx_scarf', soft=SOFT, under=('tx_scarf_shade', 0.3),
                bands=[(0.82, 1.0, 'tx_scarf_shade')] + [(0.2 + 0.2 * i, 0.26 + 0.2 * i, 'paper') for i in range(3)])
    body = Tube([c + (0, 0, 76), c + (0, 0, 10), h + (-4, 0, 0)], (74, 84 * breath, 60), 'tx', under=('tx_shade', 0.25), gloss=('tx_light', 0.35), soft=SOFT,
                kids=[belly, chevrons] + crest + face + beak + arms + [scarf, flap])
    turn_head_only = ch(p, 'head', 'turn')
    if turn_head_only:                                                 # a penguin has no neck to speak of: the whole body turns a little
        swing(body, c + (0, 0, 60), 0.4 * turn_head_only, 'y')
    if wob:
        swing(body, np3(0, 0, 0), wob, 'f')
    lean(body, p, np3(0, 0, -20))
    root = Tube([c + (0, 0, 80), c + (0, 0, 84)], (50, 48), 'tx', soft=SOFT, kids=feet + [body])
    return squash(root, p)


KINDS = dict(gloop=gloop, bramble=bramble, wisp=wisp, nina=nina, otto=otto, mimi=mimi, tux=tux)
ART = {n: grown(fn) for n, fn in KINDS.items()}
HEIGHT = dict(gloop=360, bramble=540, wisp=380, nina=360, otto=600, mimi=330, tux=320)     # how tall each one is, in its units
STRIDE = dict(gloop=40.0, bramble=64.0, wisp=60.0, nina=48.0, otto=110.0, mimi=56.0, tux=30.0)


# ------------------------------------------------------------------------------- acting: the same names for all of them
REST = {'keys': {'smile': 0.35}}
POSES = {
    'wave': {'arm_r': dict(up=150, fwd=12, bend=0.35), 'keys': dict(smile=0.9, brow=0.4), 'head': dict(rot=-6), 'body': dict(rot=-3)},
    'cheer': {'arm_r': dict(up=140, fwd=10, bend=0.15), 'arm_l': dict(up=140, fwd=10, bend=0.15), 'keys': dict(smile=1.0, open=0.7, brow=0.6, blush=0.7),
              'body': dict(dy=-6, sy=1.05, sx=0.97)},
    'surprised': {'arm_r': dict(up=70, fwd=30, bend=0.6), 'arm_l': dict(up=70, fwd=30, bend=0.6), 'keys': dict(wide=1.0, open=0.55, round=0.9, smile=0.0, brow=1.0),
                  'body': dict(bend=-6, sy=1.04, sx=0.97), 'head': dict(nod=-6)},
    'shrug': {'arm_r': dict(up=55, fwd=40, bend=0.8), 'arm_l': dict(up=55, fwd=40, bend=0.8), 'keys': dict(smile=-0.1, brow=0.8),
              'head': dict(rot=10), 'body': dict(dy=4)},
    'sad': {'keys': dict(smile=-0.9, brow=-0.1, eyes=0.0), 'head': dict(nod=12, rot=-4), 'body': dict(bend=6, dy=6, sy=0.97, sx=1.02),
            'arm_r': dict(fwd=10), 'arm_l': dict(fwd=10)},
    'cross': {'keys': dict(smile=-0.5, brow=-1.0), 'arm_r': dict(up=30, fwd=60, bend=0.9), 'arm_l': dict(up=30, fwd=60, bend=0.9),
              'head': dict(nod=4), 'body': dict(bend=-3)},
    'shy': {'keys': dict(smile=0.45, blush=1.0, eyes=-0.8, brow=0.3), 'head': dict(nod=9, rot=10), 'body': dict(rot=3, dy=2),
            'arm_r': dict(up=12, fwd=48, bend=0.75), 'arm_l': dict(up=12, fwd=48, bend=0.75)},
    'laugh': {'keys': dict(smile=1.0, open=0.9, blink=0.75, blush=1.0), 'head': dict(nod=-10, rot=6), 'body': dict(bend=-6, sy=1.03, sx=0.98),
              'arm_r': dict(up=30, fwd=50, bend=0.7), 'arm_l': dict(up=30, fwd=50, bend=0.7)},
}
ORDER = {'body': 0, 'feet': 0, 'arm_l': 5, 'arm_r': 4, 'head': 7, 'keys': 0}


def _keys(c, chan, keys):
    """keys on one channel: [(frame, value[, curve])]"""
    for k in keys:
        c.key(chan, k[0], k[1], k[2] if len(k) > 2 else 'ease')


def _wave_clip():
    """a wave: the arm goes up, the hand swings three times about the elbow, it comes down"""
    c = tl.act_clip(REST, POSES['wave'], ORDER, hold=78)
    _keys(c, 'arm_r.sw', [(0, 0.0), (30, 0.0), (40, -24.0), (52, 24.0), (64, -24.0), (76, 24.0), (88, -20.0), (100, 0.0), (c.frames - 1, 0.0)])
    return c


def _hop_clip():
    """a hop in place: it sinks, springs up (stretched, arms back), floats, lands (squashed) and settles"""
    c = tl.Clip(80, loop=False)
    _keys(c, 'body.dy', [(0, 0.0), (10, 14.0), (14, 0.0, 'rise'), (30, -4.0, 'rise'), (48, 0.0, 'fall'), (54, 16.0, 'land'), (72, 0.0)])
    _keys(c, 'feet.dy', [(0, 0.0), (14, 0.0), (30, -62.0, 'rise'), (48, 0.0, 'fall'), (80, 0.0)])
    _keys(c, 'body.sy', [(0, 1.0), (10, 0.92), (18, 1.08), (30, 1.0), (46, 1.03), (54, 0.9, 'land'), (66, 1.02), (76, 1.0)])
    _keys(c, 'body.sx', [(0, 1.0), (10, 1.05), (18, 0.95), (30, 1.0), (46, 0.98), (54, 1.08, 'land'), (66, 0.99), (76, 1.0)])
    for a in ('arm_l', 'arm_r'):
        _keys(c, a + '.up', [(0, 0.0), (10, 10.0), (24, 60.0), (44, 40.0), (56, 20.0), (76, 0.0)])
        _keys(c, a + '.fwd', [(0, 0.0), (10, -20.0), (24, 10.0), (56, 0.0), (76, 0.0)])
    _keys(c, 'keys.smile', [(0, 0.0), (14, 0.6), (60, 0.6), (80, 0.0)])
    _keys(c, 'keys.open', [(0, 0.0), (20, 0.5), (46, 0.4), (60, 0.0), (80, 0.0)])
    _keys(c, 'head.nod', [(0, 0.0), (12, 6.0), (24, -6.0), (56, 8.0), (72, 0.0)])
    c.stagger({'head': 3, 'arm_l': 4, 'arm_r': 4})
    return c


def _dance_clip():
    """a dance on a beat of 0.5 s: the body bounces and sways, the arms pump in turn, the head bobs a few frames late"""
    c = tl.Clip(120)
    c.swing('body.dy', (0.0, 10.0), 15)
    c.swing('body.rot', (-6.0, 6.0), 30)
    c.swing('body.sy', (1.0, 0.95), 15)
    c.swing('body.sx', (1.0, 1.03), 15)
    c.swing('arm_r.up', (40.0, 140.0), 30)
    c.swing('arm_l.up', (140.0, 40.0), 30)
    c.swing('arm_r.bend', (0.6, 0.2), 30)
    c.swing('arm_l.bend', (0.2, 0.6), 30)
    c.swing('head.rot', (8.0, -8.0), 30)
    c.swing('head.nod', (-4.0, 4.0), 15)
    c.swing('keys.smile', (0.6, 0.6), 60)
    c.swing('keys.open', (0.2, 0.5), 30)
    c.stagger({'head': 6, 'arm_l': 4, 'arm_r': 4})
    return c


def _talk_clip():
    """talking with no voice track: the mouth opens and closes at an uneven pace, the head nods, a hand helps"""
    c = tl.Clip(120)
    _keys(c, 'keys.open', [(0, 0.0), (7, 0.8), (13, 0.2), (21, 0.9), (26, 0.1), (36, 0.7), (44, 0.0), (58, 0.0, 'hold'),
                           (65, 0.9), (72, 0.3), (80, 0.8), (90, 0.0), (120, 0.0, 'hold')])
    _keys(c, 'keys.round', [(0, 0.0), (20, 0.5), (30, 0.0), (70, 0.4), (82, 0.0), (120, 0.0)])
    _keys(c, 'keys.brow', [(0, 0.0), (18, 0.6), (40, 0.1), (66, 0.5), (100, 0.0), (120, 0.0)])
    _keys(c, 'arm_r.up', [(0, 10.0), (30, 40.0), (60, 30.0), (90, 45.0), (120, 10.0)])
    _keys(c, 'arm_r.fwd', [(0, 10.0), (30, 50.0), (60, 40.0), (90, 55.0), (120, 10.0)])
    _keys(c, 'arm_r.bend', [(0, 0.2), (30, 0.8), (60, 0.7), (90, 0.8), (120, 0.2)])
    c.swing('head.rot', (-3.0, 3.0), 30)
    c.swing('head.nod', (0.0, -4.0), 15)
    c.stagger({'head': 5, 'arm_r': 8})
    return c


def _walk_clip():
    """walking on the spot: a state that sets go (the legs step, the arms swing against them)"""
    c = tl.Clip(60)
    c.key('go.on', 0, 1.0)
    c.swing('arm_r.fwd', (-25.0, 25.0), 30)
    c.swing('arm_l.fwd', (25.0, -25.0), 30)
    c.swing('body.dy', (0.0, -4.0), 15)
    return c


def repertoire():
    """what every member can be told to do: actions acted and back to rest, and the states talk, dance, walk and asleep"""
    rep = tl.Repertoire()
    for n, p in POSES.items():
        rep.action(n, _wave_clip() if n == 'wave' else tl.act_clip(REST, p, ORDER))
    rep.action('hop', _hop_clip())
    rep.state('dance', _dance_clip()).state('talk', _talk_clip()).state('walk', _walk_clip())
    rep.state('asleep', tl.held(REST, {'keys': dict(blink=1.0, smile=0.1), 'head': dict(nod=14, rot=8), 'body': dict(dy=6, bend=5)}))
    return rep


REP = repertoire()


def _life(name):
    """what it does by itself: it breathes, its weight shifts, its arms hang loose and sway, each part a few frames late"""
    c = tl.Clip(240)
    c.swing('body.dy', (0.0, 2.5), 90)
    c.swing('body.rot', (-1.2, 1.2), 120)
    c.swing('head.rot', (-2.0, 2.5), 120)
    c.swing('head.nod', (-1.5, 1.5), 90)
    c.swing('arm_l.up', (2.0, 7.0), 90)
    c.swing('arm_r.up', (6.0, 2.0), 90)
    c.swing('arm_l.fwd', (-3.0, 3.0), 120)
    c.swing('arm_r.fwd', (3.0, -3.0), 120)
    c.swing('arm_l.bend', (0.05, 0.12), 90)
    c.swing('arm_r.bend', (0.12, 0.05), 90)
    c.stagger({'head': 8, 'arm_l': 14, 'arm_r': 18})
    return c


class Member:
    """one of the troupe performing: its life (breath, sway, looks, blinks) under whatever it is told to do (`do`)"""

    def __init__(self, name, yaw=0.0, t1=40.0, seed=None, life=True, blink_at=()):
        self.name, self.art, self.yaw = name, ART[name], yaw
        self.show = tl.Show()
        seed = sum(map(ord, name)) if seed is None else seed
        starts = []
        if life:
            self.show.play('life', _life(name))
            look, starts = tl.glances(t1, seed, wide=0.8)
            self.show.play('look', look)
            self.show.shots('blink', tl.blink(), tl.blink_times(t1, seed, also=list(starts) + list(blink_at)))
        self._cache = {}

    def can(self):
        """{'actions': [...], 'states': [...]}"""
        return REP.names()

    def do(self, what, at, until=None):
        """an action at a time, or a state from a time to another"""
        REP.cue(self.show, what, at, until=until)
        self._cache = {}
        return self

    def pose(self, t, **more):
        """the pose at t: rest, then every layer of the show; a look turns the eyes first, then the head"""
        p = tl.merge(dict(REST, yaw=self.yaw, t=t), self.show.at(t))
        lk = p.pop('look', None) or {}
        go = (p.pop('go', None) or {}).get('on', 0.0)
        p['go'] = min(max(go, 0.0), 1.0)
        p['walk'] = t * 1.6 if p['go'] > 0 else 0.0
        if lk:
            k = dict(p.get('keys') or {})
            k['eyes'] = k.get('eyes', 0.0) + lk.get('eyes', 0.0)
            p['keys'] = k
            hd = dict(p.get('head') or {})
            hd['turn'] = hd.get('turn', 0.0) + 22.0 * lk.get('head', 0.0)
            p['head'] = hd
            p['yaw'] = p['yaw'] + 6.0 * lk.get('body', 0.0)
        if 'turn' in p:
            p['yaw'] = p['yaw'] + p.pop('turn').get('yaw', 0.0)
        p['keys'] = {k: min(max(v, -1.2), 1.25) for k, v in (p.get('keys') or {}).items()}
        p.update(more)
        return p

    def draw(self, cv, t, x, y, s=1.0, **more):
        """paint it at t with its feet at (x, y)"""
        self.art.draw(cv, self.pose(t, **more), x, y, s)


# ------------------------------------------------------------------------------- checks and sheets
def check(pal, names=None):
    """from every 30 degrees, standing, walking and in each action's strongest frame, every part is painted where it is the
    nearest; every action comes home; blush only in a few actions, never at rest"""
    bad = list(REP.check())
    if REST['keys'].get('blush'):
        bad.append('blush at rest: pink cheeks are an expression, not a face')
    flushed = [a for a, v in POSES.items() if v.get('keys', {}).get('blush')]
    if len(flushed) > len(POSES) // 2:
        bad.append(f'blush in {len(flushed)} of {len(POSES)} actions: keep it for the few that mean it')
    for n in names or KINDS:
        acts = [None] + list(POSES)
        for i, yaw in enumerate(range(0, 360, 30)):
            act = acts[i % len(acts)]
            p = dict(REST, yaw=float(yaw), t=0.37 * i, walk=0.21 * i, go=float(i % 2))
            if act:
                p.update(POSES[act])
            for part, (on, lost) in wrong_layers(ART[n].anatomy, p, (-360, -700, 360, 60), palette=pal).items():
                if max(on, lost) > 120.0:
                    bad.append(f'{n} facing {yaw} ({act or "rest"}): {part} is painted over what is nearer ({on:.0f}) or hidden though nearest ({lost:.0f})')
    return bad


def main():
    """the review sheets: the troupe together, each from every side, and the actions (--check: only the checks)"""
    import argparse
    import cairo
    from motionkit import rig
    from lab_util import palette
    ap = argparse.ArgumentParser(description=main.__doc__)
    ap.add_argument('out', nargs='?', default='out/troupe')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--only')
    a = ap.parse_args()
    pal = palette()
    names = a.only.split(',') if a.only else list(KINDS)
    if a.check:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(min(len(names), os.cpu_count() or 1)) as pool:
            bad = sorted({b for part in pool.map(check, [pal] * len(names), [[n] for n in names]) for b in part})
        print('\n'.join(bad) if bad else f'troupe: {", ".join(names)}: every part painted where it is nearest from every side; every action comes home')
        sys.exit(1 if bad else 0)
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)

    def surface(w, h):
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
        c = cairo.Context(s)
        c.set_source_rgb(*pal['bg'][:3])
        c.paint()
        return s, rig.CairoCanvas(c, pal)
    s, cv = surface(300 * len(names), 520)                             # together, at rest
    for i, n in enumerate(names):
        k = 440.0 / 620.0
        ART[n].draw(cv, dict(REST, yaw=-12.0 + 8 * i, t=0.6 * i), 150 + 300 * i, 480, k)
        cv.text(n, 300 * i + 16, 30, 20, 'muted', 'l')
    s.write_to_png(f'{a.out}-together.png')
    for n in names:                                                    # every side, walking
        s, cv = surface(260 * 8, 2 * 380)
        k = 330.0 / 620.0
        for i in range(16):
            yaw = 22.5 * i
            ART[n].draw(cv, dict(REST, yaw=yaw, t=0.3 * i, walk=0.14 * i, go=float(i >= 8)), 130 + 260 * (i % 8), 350 + 380 * (i // 8), k)
            cv.text(f'{yaw:.0f}', 260 * (i % 8) + 10, 380 * (i // 8) + 24, 16, 'muted', 'l')
        s.write_to_png(f'{a.out}-{n}-sides.png')
        acts = ['rest'] + list(POSES)
        s, cv = surface(250 * len(acts), 400)
        for i, act in enumerate(acts):
            p = dict(REST, yaw=-15.0, t=1.0)
            if act != 'rest':
                p.update({k: dict(v) for k, v in POSES[act].items()})
            ART[n].draw(cv, p, 125 + 250 * i, 370, k)
            cv.text(act, 250 * i + 10, 24, 16, 'muted', 'l')
        s.write_to_png(f'{a.out}-{n}-acts.png')
        print(n, flush=True)


if __name__ == '__main__':
    main()
