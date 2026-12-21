"""The crew: mascots made from short specs with `motionkit.presets` (no shape is placed by hand here), next to
Capi, who is drawn by hand. All of them keep the same contract, so the same acting moves every one.

    python examples/mascot-lab/crew.py out/crew        # the review sheets
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..')))
from motionkit import presets, character  # noqa: E402
from lab_util import palette  # noqa: E402

PAL = palette()
SPECS = dict(
    mimi=dict(name='Mimi', colors=dict(skin='mimi_fur', skin2='mimi_light', nose='mimi_nose', cloth='mimi_cloth', accent='mimi_cloth',
                                       ear_in='mimi_nose'),
              head='wedge', head_w=340, head_h=250, ears='pointed', muzzle='round', snout=0.8, nose='button', tail='long', body='pear', body_w=230,
              body_h=220, eye=40, eye_tall=1.3, eye_gap=150, iris='leaf', clothes=('bow',), hands='paw', arm=104),
    tobi=dict(name='Tobi', colors=dict(skin='tobi_fur', skin2='tobi_light', nose='tobi_nose', cloth='tobi_cloth', ear_in='tobi_nose'),
              head='egg', head_w=300, head_h=270, ears='long', muzzle='round', snout=0.8, nose='button', teeth='buck', tail='stub', body='pear',
              body_w=240, body_h=210, eye=34, eye_tall=1.35, eye_gap=128, clothes=('vest',), hair='tuft', marks='spots'),
    dudu=dict(name='Dudu', colors=dict(skin='dudu_fur', skin2='dudu_light', nose='dudu_nose', cloth='dudu_cloth', cloth2='dudu_cloth2'),
              head='trapezoid', head_w=330, head_h=270, ears='floppy', muzzle='slab', snout=1.25, nose='slab', teeth='row', tail='long', body='box',
              body_w=240, body_h=230, eye=36, eye_gap=140, clothes=('scarf',), accessories=('cap',), hands='paw'),
    lia=dict(name='Lia', colors=dict(skin='lia2_skin', hair='lia2_hair', cloth='lia2_cloth', accent='lia2_accent', shoe='lia2_shoe'),
             head='round', head_w=320, head_h=290, ears='side', muzzle='none', nose='human', teeth='row', hair='puffs', body='bean',
             body_w=190, body_h=180, legs=54, feet='shoe', eye=40, eye_tall=1.25, eye_gap=140, eye_y=0.0, brows='arc', whiskers=False,
             clothes=('dress',), accessories=('glasses',), hands='fingers', arm=104, arm_w=19, belly=False, chest=False, lashes=True),
    theo=dict(name='Theo', colors=dict(skin='theo_skin', hair='theo_hair', cloth='theo_cloth', cloth2='theo_cloth2', shoe='theo_shoe'),
              head='slab', head_w=310, head_h=280, ears='side', muzzle='none', nose='human', hair='spiky', body='box', body_w=190,
              body_h=176, legs=58, feet='boot', eye=36, eye_tall=1.25, eye_gap=132, eye_y=0.02, brows='slab', whiskers=False, freckles=True,
              clothes=('overalls',), hands='fingers', arm=104, arm_w=19, belly=False, chest=False),
    zeca=dict(name='Zeca', colors=dict(skin='zeca_skin', skin2='zeca_light', nose='zeca_nose', cloth='zeca_cloth'),
              head='wedge', head_w=380, head_h=220, ears='bump', muzzle='none', nose='dots', kind='animal', fur=False, marks='spots', hands='paw', body='pear', body_w=260, body_h=200,
              eye=46, eye_tall=1.1, eye_gap=190, eye_y=-0.5, eyes='round', brows='none', whiskers=False, accessories=('crown',),
              cheeks=True, belly=True, chest=False, arm=126),
    rafa=dict(name='Rafa', colors=dict(skin='rafa_fur', skin2='rafa_light', nose='rafa_nose', cloth='rafa_cloth', accent='rafa_cloth', ear_in='rafa_nose'),
              head='wedge', head_w=350, head_h=240, ears='pointed', muzzle='pointed', snout=1.0, nose='button', tail='fluffy', body='wedge', body_w=220,
              body_h=220, eye=36, eye_tall=1.3, eye_gap=140, clothes=('scarf',), hands='paw', marks='none'),
    bento=dict(name='Bento', colors=dict(skin='bento_fur', skin2='bento_light', nose='bento_nose', cloth='bento_cloth', cloth2='bento_cloth2'),
               head='round', head_w=330, head_h=290, ears='round', muzzle='slab', snout=0.9, nose='slab', tail='stub', body='pear', body_w=280,
               body_h=240, eye=32, eye_gap=128, accessories=('beanie',), clothes=('vest',), hands='paw'),
    pipa=dict(name='Pipa', colors=dict(skin='pipa_skin', skin2='pipa_light', nose='pipa_nose', cloth='pipa_cloth', accent='pipa_cloth', ear_in='pipa_nose'),
              head='slab', head_w=330, head_h=270, ears='pointed', muzzle='disc', snout=1.0, nose='dots', whiskers=False, tail='stub', body='pear',
              body_w=270, body_h=220, eye=34, eye_tall=1.25, eye_gap=136, fur=False, accessories=('flower',), clothes=('bow',), marks='spots', hands='paw'),
    pio=dict(name='Pio', colors=dict(skin='pio_fur', skin2='pio_light', nose='pio_beak', cloth='pio_cloth', accent='pio_cloth'),
             head='egg', head_w=300, head_h=260, ears='none', muzzle='bill', snout=1.0, nose='none', hair='tuft', body='pear', body_w=250,
             body_h=200, eye=40, eye_tall=1.2, eye_gap=132, eye_y=-0.2, fur=False, arm=96, clothes=('scarf',), marks='spots', tail='stub', accessories=('beanie',)),
    nino=dict(name='Nino', colors=dict(skin='nino_fur', skin2='nino_light', nose='nino_nose', cloth='nino_cloth', cloth2='nino_cloth2', ear_in='nino_nose'),
              head='pear', head_w=300, head_h=250, ears='big', muzzle='pointed', snout=0.7, nose='button', teeth='buck', tail='long', body='bean',
              body_w=200, body_h=200, eye=36, eye_tall=1.3, eye_gap=124, clothes=('tee',), hands='paw', chest=False, belly=False),
    leo=dict(name='Leo', colors=dict(skin='leo_fur', skin2='leo_light', hair='leo_mane', nose='leo_nose', cloth='leo_cloth'),
             head='trapezoid', head_w=320, head_h=270, ears='round', muzzle='slab', snout=1.0, nose='slab', hair='curly', tail='long', body='box',
             body_w=250, body_h=230, eye=34, eye_gap=136, accessories=('crown',), hands='paw', kind='animal'),
    nana=dict(name='Nana', colors=dict(skin='nana_skin', hair='nana_hair', cloth='nana_cloth', accent='nana_accent', shoe='nana_shoe'),
              head='round', head_w=310, head_h=280, ears='side', muzzle='none', nose='human', hair='bun', body='pear', body_w=230,
              body_h=210, legs=40, feet='shoe', eye=32, eye_tall=1.15, eye_gap=132, brows='arc', whiskers=False, clothes=('dress',),
              accessories=('glasses',), hands='fingers', arm=104, arm_w=19, belly=False, chest=False),
    beto=dict(name='Beto', colors=dict(skin='beto_skin', hair='beto_hair', cloth='beto_cloth', cloth2='beto_cloth2', accent='beto_accent', shoe='beto_shoe'),
              head='slab', head_w=290, head_h=270, ears='side', muzzle='none', nose='human', teeth='row', hair='fringe', body='tee',
              body_w=220, body_h=230, legs=110, feet='boot', eye=30, eye_tall=1.2, eye_gap=120, eye_y=0.0, brows='slab', whiskers=False,
              clothes=('tee',), accessories=('cap',), freckles=True, hands='fingers', arm=128, arm_w=21, belly=False, chest=False),
    maya=dict(name='Maya', colors=dict(skin='maya_skin', hair='maya_hair', cloth='maya_cloth', cloth2='maya_cloth2', accent='maya_accent', shoe='maya_shoe'),
              head='egg', head_w=310, head_h=285, ears='side', muzzle='none', nose='human', hair='long', body='bean', body_w=190,
              body_h=180, legs=60, feet='shoe', eye=40, eye_tall=1.25, eye_gap=136, brows='arc', whiskers=False, freckles=True, lashes=True,
              clothes=('overalls',), accessories=('flower',), hands='fingers', arm=104, arm_w=19, belly=False, chest=False),
    kai=dict(name='Kai', colors=dict(skin='kai_skin', hair='kai_hair', cloth='kai_cloth', cloth2='kai_cloth2', accent='kai_accent', shoe='kai_shoe'),
             head='trapezoid', head_w=320, head_h=280, ears='side', muzzle='none', nose='human', teeth='row', hair='curly', body='box',
             body_w=200, body_h=180, legs=56, feet='shoe', eye=38, eye_tall=1.25, eye_gap=134, eye_y=0.02, brows='slab', whiskers=False,
             clothes=('tee',), accessories=('glasses',), hands='fingers', arm=104, arm_w=19, belly=False, chest=False),
)
CREW = {n: presets.build(s, PAL) for n, s in SPECS.items()}
RIDES = dict(
    bibi=dict(name='Bibi', kind='car', colors=dict(skin='bibi_body', accent='bibi_accent')),
    tuco=dict(name='Tuco', kind='truck', length=600, cabin_w=230, colors=dict(skin='tuco_body', accent='tuco_accent'), extras=('antenna',)),
    bus=dict(name='Juba', kind='bus', length=640, height=130, cabin_h=120, eye_gap=150, colors=dict(skin='juba_body', accent='juba_accent'),
             extras=('rack',)),
)
CREW.update({n: presets.vehicle(s, PAL) for n, s in RIDES.items()})
CAST = CREW


GROUPS = dict(animals1=['mimi', 'tobi', 'dudu', 'zeca', 'rafa', 'bento'], animals2=['pipa', 'pio', 'nino', 'leo'],
              people=['lia', 'theo', 'maya', 'kai', 'nana', 'beto'], rides=['bibi', 'tuco', 'bus'])
YAWS = (0, 35, 70, 90, 135, 180, 225, 270, 325)


def main():
    """the review sheets, one set per group: standing, every side, every expression, the standard poses"""
    import argparse
    import cairo
    from motionkit import rig, drawn
    ap = argparse.ArgumentParser(description=main.__doc__)
    ap.add_argument('out', nargs='?', default='out/crew', help='where the sheets go: <out>-<group>-standing.png and so on')
    ap.add_argument('--zoo', action='store_true', help='the animals of zoo.py instead of the crew')
    a = ap.parse_args()
    out = a.out
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    CREW, GROUPS = globals()['CREW'], globals()['GROUPS']
    if a.zoo:
        import zoo
        CREW, GROUPS = zoo.CAST, zoo.GROUPS

    def page(w, h):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        c.set_source_rgb(*PAL['bg'][:3])
        c.paint()
        return s, c, rig.CairoCanvas(c, PAL)

    def still(ch, pose, cv, x, y, sc):
        ch.actor(lambda t: pose, blinks=False).draw(cv, 9.0, x, y, sc)
    for g, names in GROUPS.items():
        ride = g == 'rides'
        cw_ = 520 if ride else 330
        s, c, cv = page(cw_ * len(names), 520)                       # standing
        for i, n in enumerate(names):
            ch = CREW[n]
            still(ch, ch.rest, cv, cw_ / 2 + cw_ * i, 490, 0.6 if ride else 0.62)
            cv.text(f"{ch.name}: {ch.art.count()['shapes']} shapes", 16 + cw_ * i, 28, 18, 'muted', 'l')
        s.write_to_png(f'{out}-{g}-standing.png')
        cw_, rh = (330, 230) if ride else (215, 280)                 # every side
        s, c, cv = page(cw_ * len(YAWS), rh * len(names) + 30)
        for j, n in enumerate(names):
            ch = CREW[n]
            for i, yw in enumerate(YAWS):
                still(ch, dict(ch.rest, yaw=yw), cv, cw_ / 2 + cw_ * i, 30 + rh * (j + 1) - 14, 0.36 if ride else 0.4)
                if j == 0:
                    cv.text(f'{yw} degrees', 10 + cw_ * i, 22, 15, 'muted', 'l')
        s.write_to_png(f'{out}-{g}-sides.png')
        ex = list(character.EXPRESSIONS)                             # every expression
        cw_, rh = (270, 200) if ride else (180, 190)
        s, c, cv = page(cw_ * len(ex), rh * len(names) + 30)
        for j, n in enumerate(names):
            ch = CREW[n]
            hp = ch.art.names['head']['shape'].pts
            hx, hy_, hh = 0.0, (hp[:, 1].max() + hp[:, 1].min()) / 2, np.ptp(hp[:, 1])
            sc = 0.3 if ride else min(150.0 / np.ptp(hp[:, 0]), 150.0 / hh) * 0.86
            for i, e in enumerate(ex):
                c.save()
                c.rectangle(cw_ * i, 30 + rh * j, cw_, rh)
                c.clip()
                pose = drawn.blend(dict(ch.rest, yaw=(25 if ride else 18 * ((i % 3) - 1))), character.express(ch, e), 1.0)
                if ride:
                    still(ch, pose, cv, cw_ / 2 + cw_ * i, 30 + rh * (j + 1) - 20, sc)
                else:
                    still(ch, pose, cv, cw_ / 2 + cw_ * i, 30 + rh * j + rh / 2 + 6 - hy_ * sc, sc)
                c.restore()
                if j == 0:
                    cv.text(e, 10 + cw_ * i, 22, 15, 'muted', 'l')
        s.write_to_png(f'{out}-{g}-faces.png')
        P = {n: character.standard_poses(CREW[n]) for n in names}   # the standard poses, a little turned
        pn = list(P[names[0]])
        cw_, rh = (330, 230) if ride else (215, 290)
        s, c, cv = page(cw_ * len(pn) * (1 if ride else 2), rh * ((len(names) + (0 if ride else 1)) // (1 if ride else 2)) + 30)
        for j, n in enumerate(names):
            col, row = (0, j) if ride else (j % 2, j // 2)
            for i, q in enumerate(pn):
                x = cw_ / 2 + cw_ * (i + col * len(pn))
                still(CREW[n], dict(P[n][q], yaw=CREW[n].rest.get('yaw', 0.0) + (0 if ride else (-22 if i % 2 else 22))), cv, x, 30 + rh * (row + 1) - 14,
                      0.36 if ride else 0.4)
                if row == 0:
                    cv.text(q, x - cw_ / 2 + 10, 22, 15, 'muted', 'l')
        s.write_to_png(f'{out}-{g}-poses.png')
    bad = 0
    for n, ch in CREW.items():
        a = character.audit(ch)
        bad += len(a)
        print(n, ch.art.count()['shapes'], a or 'ok')
    return bad


if __name__ == '__main__':
    sys.exit(1 if main() else 0)
