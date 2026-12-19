"""The crew: mascots made from short specs with `motionkit.presets` (no shape is placed by hand here), next to
Capi, who is drawn by hand. All of them keep the same contract, so the same acting moves every one.

    python examples/mascot-lab/crew.py out/crew        # the review sheets
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..')))
from motionkit import presets, character  # noqa: E402
from lab_util import palette  # noqa: E402

PAL = palette()
SPECS = dict(
    mimi=dict(name='Mimi', colors=dict(skin='mimi_fur', skin2='mimi_light', nose='mimi_nose', cloth='mimi_cloth', accent='mimi_cloth',
                                       ear_in='mimi_nose'),
              head='wedge', head_w=340, head_h=250, ears='pointed', muzzle='round', nose='button', tail='long', body='pear', body_w=230,
              body_h=220, eye=40, eye_tall=1.3, eye_gap=150, iris='leaf', clothes=('bow',), hands='paw', arm=104),
    tobi=dict(name='Tobi', colors=dict(skin='tobi_fur', skin2='tobi_light', nose='tobi_nose', cloth='tobi_cloth', ear_in='tobi_nose'),
              head='egg', head_w=300, head_h=270, ears='long', muzzle='round', nose='button', teeth='buck', tail='stub', body='pear',
              body_w=240, body_h=210, eye=34, eye_tall=1.35, eye_gap=128, clothes=('vest',), hair='tuft', marks='spots'),
    dudu=dict(name='Dudu', colors=dict(skin='dudu_fur', skin2='dudu_light', nose='dudu_nose', cloth='dudu_cloth', cloth2='dudu_cloth2'),
              head='trapezoid', head_w=330, head_h=270, ears='floppy', muzzle='slab', nose='slab', teeth='row', tail='long', body='box',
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
)
CREW = {n: presets.build(s, PAL) for n, s in SPECS.items()}
RIDES = dict(
    bibi=dict(name='Bibi', kind='car', colors=dict(skin='bibi_body', accent='bibi_accent')),
    tuco=dict(name='Tuco', kind='truck', length=600, cabin_w=230, colors=dict(skin='tuco_body', accent='tuco_accent'), extras=('antenna',)),
    bus=dict(name='Juba', kind='bus', length=640, height=130, cabin_h=120, eye_gap=150, colors=dict(skin='juba_body', accent='juba_accent'),
             extras=('rack',)),
)
CREW.update({n: presets.vehicle(s, PAL) for n, s in RIDES.items()})


def main():
    """the review sheets: the crew standing, and the crew in the six standard poses"""
    import cairo
    from motionkit import rig
    out = sys.argv[1] if len(sys.argv) > 1 else 'out/crew'
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    names = list(CREW)

    def page(w, h):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        c.set_source_rgb(*PAL['bg'][:3])
        c.paint()
        return s, rig.CairoCanvas(c, PAL)
    names = [n for n in CREW if n not in RIDES]
    s, cv = page(330 * len(names), 520)
    for i, n in enumerate(names):
        ch = CREW[n]
        ch.actor(lambda t, ch=ch: ch.rest, blinks=False).draw(cv, 9.0, 165 + 330 * i, 490, 0.62)
        cv.text(f"{ch.name}: {ch.art.count()['shapes']} shapes", 16 + 330 * i, 28, 18, 'muted', 'l')
    s.write_to_png(out + '-lineup.png')
    names = list(CREW)
    s, cv = page(560 * len(RIDES), 420)
    for i, n in enumerate(RIDES):
        ch = CREW[n]
        ch.actor(lambda t, ch=ch: ch.rest, blinks=False).draw(cv, 9.0, 280 + 560 * i, 390, 0.7)
        cv.text(f"{ch.name}: {ch.art.count()['shapes']} shapes", 16 + 560 * i, 28, 18, 'muted', 'l')
    s.write_to_png(out + '-rides.png')
    for n in names:
        ch = CREW[n]
        P = character.standard_poses(ch)
        s, cv = page(330 * 7, 470)
        for i, (pn, pose) in enumerate(list(P.items()) + [('turn', dict(P['rest'], turn=0.9, nod=-0.3))]):
            ch.actor(lambda t, pose=pose: pose, blinks=False).draw(cv, 9.0, 165 + 330 * i, 445, 0.58)
            cv.text(pn, 16 + 330 * i, 28, 18, 'muted', 'l')
        s.write_to_png(f'{out}-{n}.png')
    for n in names:
        print(n, CREW[n].art.count(), character.audit(CREW[n]))


if __name__ == '__main__':
    main()
