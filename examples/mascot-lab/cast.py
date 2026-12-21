"""The mascot lab's cast on motionkit.puppet: four original characters, each a short design record. They are
posed in 3D and drawn flat, so each one has every angle and every cycle.

    Miso   a fox: snout, pointed ears, a big tail with a pale tip, dark socks, a scarf that trails
    Bibo   a penguin: beak, flippers, a white front, a bobble hat
    Tuck   a little dinosaur: long snout, back spikes, a heavy tail, small arms
    Lia    a child: hair, a face, a shirt with sleeves, shorts, shoes, two bunches that swing

    from cast import CAST
    p = puppet.Puppet(CAST['miso'], pose_fn, x=640, y=600)

python examples/mascot-lab/cast.py out/cast    wide review sheets per character: angles, feelings and poses
"""
import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import rig, puppet  # noqa: E402

MISO = dict(
    name='miso',
    cols=dict(body='miso_body', belly='miso_cream', snout='miso_cream', hand='miso_sock', leg='miso_sock',
              thigh='miso_body', foot='miso_sock', ear_in='miso_ear_in', tail_tip='miso_cream', cheek='miso_cheek',
              brow='miso_sock'),
    hip_h=76, spine=58, torso=(44, 50, 40), leg=(33, 32),
    head=(98, 84, 86), eyes='white', eye=(32, 10, 24), cheek=(58, -12, 14),
    snout=dict(up=-22, fwd=58, radii=(37, 27, 40)), nose=(24, 11, 8), mouth=(-38, 12),
    head_shape=dict(front=[(2, 1.0), (20, 1.2), (40, 1.0), (90, 0.96), (140, 1.0), (160, 1.2), (178, 1.0), (270, 0.98)],
                    side=[(0, 1.0), (90, 0.97), (136, 1.0), (156, 1.17), (176, 1.0), (270, 0.98)]),
    bib=[(-22, -30), (-27, -12), (-17, -15), (-21, 4), (-10, 0), (-6, 20), (0, 12), (6, 20), (10, 0), (21, 4), (17, -15),
         (27, -12), (22, -30), (0, -36)],
    ears=dict(kind='point', lon=44, lat=50, length=74, r=31, up=72, splay=16, inner=0.5),
    tail=dict(y=8, back=38, length=150, r=[14, 28, 38, 40, 30, 14], lift=0.4, curl=0.9, tip=1),
    extras=[dict(kind='blob', on='neck', at=(0, 27, 3), radii=(46, 15, 44), col='miso_scarf', z=60),
            dict(kind='chain', on='neck', pts=[(24, 30, 36), (32, 54, 42), (34, 78, 40)], r=[11, 11, 10],
                 col='miso_scarf', soft=3.5, z=-14)],
)

BIBO = dict(
    name='bibo',
    cols=dict(body='bibo_body', belly='bibo_white', face='bibo_white', beak='bibo_beak', beak_low='bibo_beak_low',
              foot='bibo_foot', leg='bibo_foot', cheek='bibo_cheek', lid='bibo_white', brow='bibo_body_shade'),
    hip_h=66, spine=56, torso=(60, 68, 52), belly=(-4, 50, 54), belly_fwd=8,
    neck=14, head_up=52, head=(80, 72, 74), face=dict(up=-8, fwd=22, radii=(64, 54, 58), patch=(-4, 84, 62)),
    eyes='dot', eye=(34, 16, 24), cheek=(56, -14, 13), mouth=(-30, 10),
    beak=dict(up=-12, fwd=62, radii=(20, 12, 20)),
    shoulder=(52, 8), arm=(34, 30), arm_r=(15, 14, 9),
    hip_x=24, foot_x=30, leg=(29, 28), leg_r=(11, 10, 9), foot=(25, 11, 32), foot_fwd=16,
    tail=dict(y=-6, back=52, length=30, r=[16, 12, 6], lift=-0.1, curl=0.2),
    extras=[dict(kind='blob', on='head', at=(0, -60, -6), radii=(66, 32, 62), col='bibo_hat', z=200, lift=6),
            dict(kind='ball', on='head', at=(0, -96, -6), r=18, col='bibo_pom', soft=4.0, z=200)],
)

TUCK = dict(
    name='tuck',
    cols=dict(body='tuck_body', belly='tuck_belly', cheek='tuck_cheek', nose='tuck_body_shade', brow='tuck_body_shade'),
    hip_h=64, spine=58, torso=(56, 60, 44), belly=(-8, 38, 40), belly_fwd=10,
    head=(86, 78, 82), head_up=60, head_fwd=10, eyes='white', eye=(34, 22, 23), cheek=(62, -6, 13),
    snout=dict(up=-16, fwd=58, radii=(52, 36, 50)), mouth=(-22, 30), nose=None, head_join=16,
    head_shape=dict(front=[(232, 1.0), (250, 1.09), (270, 1.0), (290, 1.09), (308, 1.0)], side=[(250, 1.0), (285, 1.07), (320, 1.0)]),
    shoulder=(40, 10), arm=(30, 28), arm_r=(13, 12, 12),
    hip_x=30, foot_x=38, leg=(27, 25), leg_r=(23, 20, 17), foot=(25, 14, 34), foot_fwd=12,
    tail=dict(y=6, back=40, length=150, r=[40, 34, 26, 18, 10], lift=0.12, curl=-0.2, spikes=(11, 'tuck_spike')),
    spikes=dict(r=13, col='tuck_spike', lats=(8, 42, 76)),
)

LIA = dict(
    name='lia',
    cols=dict(body='lia_shirt', hips='lia_shorts', head='lia_hair', face='lia_skin', hair='lia_hair',
              sleeve='lia_shirt', arm='lia_skin', hand='lia_skin', thigh='lia_shorts', leg='lia_skin',
              foot='lia_shoe', cheek='lia_cheek', brow='lia_hair', nose='lia_skin_shade', lid='lia_skin'),
    hip_h=88, spine=52, torso=(34, 40, 36), split_hips=True, belly_fwd=4,
    neck=18, head_up=62, head=(92, 86, 88), face=dict(up=-18, fwd=20, radii=(79, 63, 74), patch=(-24, 112, 94)),
    eyes='white', eye=(29, 8, 21), cheek=(52, -18, 13), mouth=(-38, 12), nose=(-14, 6, 4.5),
    shoulder=(36, 2), arm=(34, 32), arm_r=(14, 12, 13),
    hip_x=19, foot_x=23, leg=(39, 38), leg_r=(16, 13, 12), foot=(17, 12, 27), foot_fwd=9,
    extras=[dict(kind='chain', on='head', pts=[(-84, -30, -20), (-112, -34, -30), (-124, -8, -34)], r=[20, 26, 20],
                 col='lia_hair', soft=4.0),
            dict(kind='chain', on='head', pts=[(84, -30, -20), (112, -34, -30), (124, -8, -34)], r=[20, 26, 20],
                 col='lia_hair', soft=4.0),
            dict(kind='ball', on='head', at=(-80, -34, -18), r=11, col='lia_band', z=3),
            dict(kind='ball', on='head', at=(80, -34, -18), r=11, col='lia_band', z=3)],
)

CAST = dict(miso=MISO, bibo=BIBO, tuck=TUCK, lia=LIA)

FACES = {
    'neutral': dict(),
    'happy': dict(smile=1.0, cheek=1.0),
    'joy': dict(smile=1.0, joy=1.0, cheek=1.0, open=0.6, ear=-0.1),
    'surprised': dict(smile=0.0, brow=0.9, open=0.65, sq=-0.05, ear=-0.2),
    'sad': dict(smile=-0.8, brow=0.15, brow_tilt=-1.0, look_y=0.6, lid=0.3, cheek=0.3, ear=0.5, head_pitch=0.2,
                tail_lift=-0.5),
    'angry': dict(smile=-0.6, brow=-0.3, brow_tilt=1.2, lid=0.25, cheek=0.9, ear=0.25, head_pitch=0.1),
    'sleepy': dict(smile=0.2, lid=0.6, blink=0.0, ear=0.35, head_roll=0.12),
    'curious': dict(smile=0.3, brow=0.5, brow_tilt=-0.25, look_x=0.7, look_y=-0.4, head_roll=-0.14, ear=-0.15),
}

POSES = {
    'stand': dict(),
    'wave': dict(puppet.wave(0.8), smile=1.0),
    'cheer': dict(lhx=0.85, lhy=-0.7, rhx=0.85, rhy=-0.7, lhz=0.25, rhz=0.25, smile=1.0, joy=1.0, open=0.7, y=-26, lfy=10, rfy=10, sq=-0.08),
    'point': dict(rhx=0.95, rhy=-0.05, rhz=0.25, head_yaw=0.35, look_x=0.8, lean=0.05),
    'hands on hips': dict(lhx=0.42, lhy=0.52, lhz=0.2, rhx=0.42, rhy=0.52, rhz=0.2, smile=0.8),
    'think': dict(rhx=-0.12, rhy=-0.12, rhz=0.75, head_roll=0.14, look_x=-0.5, look_y=-0.6, smile=0.1, brow=0.4),
    'crouch': dict(bob=30, pitch=0.3, head_pitch=-0.25, lhz=0.3, rhz=0.3, sq=0.06),
    'step': dict(puppet.walk(0.12)),
    'run': dict(puppet.run(0.06)),
}


def _sheet(design, cells, out, cols=8, cw=330, ch=360, s=0.78):
    import cairo
    from lab_util import palette
    from motionkit import lips
    pal = palette()
    rows = (len(cells) + cols - 1) // cols
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, cols * cw, rows * ch)
    ctx = cairo.Context(surf)
    ctx.set_source_rgba(*pal['bg'])
    ctx.paint()
    cv = rig.CairoCanvas(ctx, pal)
    for i, (name, pose, extra) in enumerate(cells):
        x, y = (i % cols) * cw + cw / 2, (i // cols) * ch + ch - 30
        P = dict(pose, blink=0.0, jiggle=0.0)
        m = puppet.Puppet(design, lambda t, P=P: P, x, y, s)
        mouth = dict(lips.SHAPES[extra], k=1) if extra in lips.SHAPES else None
        m.draw(cv, 0.0, mouth=mouth, xray=extra == 'xray')
        cv.text(name, (i % cols) * cw + 14, (i // cols) * ch + 28, 18, 'muted', 'l')
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    surf.write_to_png(out)
    return out


def angles(design, out):
    """one wide sheet: the character from eight sides, standing and in mid step"""
    cells = [(f'turn {a}', dict(turn=a), None) for a in range(0, 360, 45)]
    cells += [(f'step, turn {a}', dict(puppet.walk(0.12), turn=a), None) for a in range(0, 360, 45)]
    return _sheet(design, cells, out)


def feelings(design, out):
    """one wide sheet: feelings and mouth shapes at a three-quarter view, the head turned and tipped"""
    cells = [(n, dict(f, turn=25), None) for n, f in FACES.items()]
    cells += [('says A (m b p)', dict(turn=25), 'A'), ('says D (ah)', dict(turn=25), 'D'),
              ('says F (oo)', dict(turn=25), 'F'), ('head left', dict(head_yaw=-0.7), None),
              ('head right', dict(head_yaw=0.7), None), ('head up', dict(head_pitch=-0.45), None),
              ('head down', dict(head_pitch=0.45), None), ('rig', dict(turn=25), 'xray')]
    return _sheet(design, cells, out)


def poses(design, out):
    """one wide sheet: body poses at a three-quarter view and from the side"""
    cells = [(n, dict(f, turn=30), None) for n, f in POSES.items()]
    cells += [(n + ', side', dict(f, turn=90), None) for n, f in list(POSES.items())[:6]]
    return _sheet(design, cells, out)


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description='the review sheets: angles, feelings and poses of each character')
    ap.add_argument('out', nargs='?', default='out/cast', help='where the sheets go: <out>-<name>-angles.png and so on')
    ap.add_argument('only', nargs='?', help='some characters, with commas')
    a = ap.parse_args()
    prefix, only = a.out, a.only.split(',') if a.only else list(CAST)
    for name in only:
        print(angles(CAST[name], f'{prefix}-{name}-angles.png'))
        print(feelings(CAST[name], f'{prefix}-{name}-feelings.png'))
        print(poses(CAST[name], f'{prefix}-{name}-poses.png'))
