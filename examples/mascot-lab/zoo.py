"""The zoo: animals of a zoo as mascots, each a spec for `motionkit.presets` (no shape is placed by hand). The lion,
the fox, the bear and the frog of `crew.py` belong to it too.

    python examples/mascot-lab/crew.py out/zoo --zoo            # the review sheets of the zoo
    python -m motionkit.mascot_test examples/mascot-lab/zoo.py  # the standard test of every one
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..')))
from motionkit import presets  # noqa: E402
from lab_util import palette  # noqa: E402

PAL = palette()
SPECS = dict(
    tito=dict(name='Tito', colors=dict(skin='tito_fur', skin2='tito_light', nose='tito_nose', cloth='tito_cloth', accent='tito_cloth'),
         head='round', head_w=340, head_h=280, ears='big', muzzle='trunk', nose='none', teeth='tusks', tail='stub', body='pear', body_w=290,
         body_h=240, eye=30, eye_gap=150, eye_y=-0.16, fur=False, clothes=('bow',), hands='paw', whiskers=False),
    gigi=dict(name='Gigi', colors=dict(skin='gigi_fur', skin2='gigi_light', nose='gigi_nose', cloth='gigi_cloth', accent='gigi_cloth'),
         head='egg', head_w=250, head_h=230, ears='round', muzzle='round', snout=1.1, nose='dots', tail='stub', body='pear', body_w=220, body_h=200, neck=170,
         neck_w=84, eye=32, eye_tall=1.3, eye_gap=112, fur=False, marks='spots', accessories=('horns',), clothes=('scarf',), whiskers=False,
         lashes=True),
    zuzu=dict(name='Zuzu', colors=dict(skin='zuzu_fur', skin2='zuzu_light', nose='zuzu_nose', cloth='zuzu_cloth', accent='zuzu_cloth', mark='zuzu_nose', hair='zuzu_nose'),
         head='egg', head_w=280, head_h=270, ears='pointed', muzzle='slab', snout=1.3, nose='dots', hair='spiky', tail='stub', body='box', body_w=230,
         body_h=220, neck=30, eye=34, eye_tall=1.25, eye_gap=124, fur=False, marks='stripes', kind='animal', clothes=('bow',), whiskers=False),
    tigo=dict(name='Tigo', colors=dict(skin='tigo_fur', skin2='tigo_light', nose='tigo_nose', cloth='tigo_cloth', accent='tigo_cloth', mark='tigo_nose'),
         head='slab', head_w=340, head_h=260, ears='round', muzzle='round', snout=0.9, nose='button', tail='long', body='wedge', body_w=250, body_h=230, eye=36,
         eye_gap=140, marks='stripes', clothes=('scarf',), hands='paw'),
    kiko=dict(name='Kiko', colors=dict(skin='kiko_fur', skin2='kiko_light', nose='kiko_nose', cloth='kiko_cloth', accent='kiko_cloth'),
         head='round', head_w=300, head_h=270, ears='big', muzzle='round', nose='dots', mask='face', tail='long', body='bean', body_w=200,
         body_h=200, eye=36, eye_tall=1.2, eye_gap=120, arm=130, chest=False, clothes=('tee',), whiskers=False),
    gogo=dict(name='Gogo', colors=dict(skin='gogo_fur', skin2='gogo_light', nose='gogo_nose', cloth='gogo_cloth', accent='gogo_cloth'),
         head='trapezoid', head_w=330, head_h=290, ears='side', muzzle='slab', snout=0.8, nose='dots', mask='face', body='wedge', body_w=320, body_h=250,
         eye=30, eye_gap=120, eye_y=-0.2, arm=150, arm_w=30, brows='slab', whiskers=False, clothes=('bow',)),
    popo=dict(name='Popo', colors=dict(skin='popo_fur', skin2='popo_light', nose='popo_nose', cloth='popo_cloth', accent='popo_cloth'),
         head='trapezoid', head_w=360, head_h=280, ears='round', muzzle='wide', snout=1.0, nose='dots', teeth='row', tail='stub', body='pear', body_w=310,
         body_h=230, eye=28, eye_gap=150, eye_y=-0.3, fur=False, whiskers=False, accessories=('flower',)),
    rino=dict(name='Rino', colors=dict(skin='rino_fur', skin2='rino_light', nose='rino_nose', cloth='rino_cloth', accent='rino_cloth'),
         head='trapezoid', head_w=340, head_h=270, ears='pointed', muzzle='slab', snout=1.3, nose='horn', tail='stub', body='box', body_w=300, body_h=230,
         eye=28, eye_gap=150, eye_y=-0.3, fur=False, whiskers=False, clothes=('vest',)),
    bambu=dict(name='Bambu', colors=dict(skin='bambu_fur', skin2='bambu_light', nose='bambu_nose', cloth='bambu_cloth', accent='bambu_cloth',
         ear='bambu_nose', limb='bambu_nose', mask='bambu_nose'),
         head='round', head_w=340, head_h=290, ears='round', muzzle='round', nose='button', mask='eyes', tail='stub', body='pear', body_w=290,
         body_h=240, eye=30, eye_gap=140, belly=False, chest=False, clothes=('scarf',), hands='paw'),
    koa=dict(name='Koa', colors=dict(skin='koa_fur', skin2='koa_light', nose='koa_nose', cloth='koa_cloth', accent='koa_cloth'),
         head='round', head_w=320, head_h=270, ears='big', muzzle='none', nose='slab', kind='animal', tail='none', body='pear', body_w=250,
         body_h=220, eye=30, eye_gap=150, whiskers=False, clothes=('bow',), hands='paw'),
    juju=dict(name='Juju', colors=dict(skin='juju_fur', skin2='juju_light', nose='juju_nose', cloth='juju_cloth', accent='juju_cloth'),
         head='pear', head_w=270, head_h=250, ears='long', muzzle='pointed', snout=1.0, nose='button', tail='thick', body='pear', body_w=260, body_h=260, neck=24,
         eye=34, eye_tall=1.25, eye_gap=116, clothes=('scarf',), hands='paw'),
    pingo=dict(name='Pingo', colors=dict(skin='pingo_fur', skin2='pingo_light', nose='pingo_nose', cloth='pingo_cloth', accent='pingo_cloth'),
         head='round', head_w=300, head_h=260, ears='none', muzzle='beak', snout=1.1, nose='none', mask='face', body='pear', body_w=280, body_h=230, eye=34,
         eye_gap=120, eye_y=-0.18, fur=False, arm=100, accessories=('beanie',), clothes=('scarf',), brows='none'),
    flora=dict(name='Flora', colors=dict(skin='flora_fur', skin2='flora_light', nose='flora_nose', cloth='flora_cloth', accent='flora_cloth'),
         head='egg', head_w=220, head_h=210, ears='none', muzzle='hook', snout=1.3, nose='none', hair='tuft', body='bean', body_w=230, body_h=190, neck=150,
         neck_w=56, legs=120, feet='paw', eye=30, eye_tall=1.25, eye_gap=96, fur=False, arm=96, belly=False, chest=False, brows='none',
         accessories=('flower',), lashes=True, clothes=('bow',)),
    croco=dict(name='Croco', colors=dict(skin='croco_fur', skin2='croco_light', nose='croco_nose', cloth='croco_cloth', accent='croco_cloth'),
         head='trapezoid', head_w=320, head_h=250, ears='bump', muzzle='long', snout=1.25, nose='dots', teeth='row', tail='thick', body='box', body_w=260,
         body_h=230, eye=34, eye_gap=150, eye_y=-0.55, eyes='round', fur=False, marks='spots', whiskers=False, brows='none', clothes=('bow',),
         hands='paw'),
    lolo=dict(name='Lolo', colors=dict(skin='lolo_fur', skin2='lolo_light', nose='lolo_nose', cloth='lolo_cloth', accent='lolo_cloth'),
         head='egg', head_w=280, head_h=260, ears='none', muzzle='hook', snout=1.0, nose='none', hair='tuft', mask='face', tail='long', body='pear', body_w=240,
         body_h=210, eye=34, eye_gap=120, eye_y=-0.2, fur=False, arm=100, brows='none', clothes=('vest',)),
    tuca=dict(name='Tuca', colors=dict(skin='tuca_fur', skin2='tuca_light', nose='tuca_nose', cloth='tuca_cloth', accent='tuca_cloth'),
         head='round', head_w=280, head_h=260, ears='none', muzzle='hook', snout=2.2, nose='none', mask='face', tail='stub', body='pear', body_w=240,
         body_h=220, eye=34, eye_gap=116, eye_y=-0.22, fur=False, arm=100, brows='none', clothes=('bow',), accessories=('flower',)),
    olga=dict(name='Olga', colors=dict(skin='olga_fur', skin2='olga_light', nose='olga_nose', cloth='olga_cloth', accent='olga_cloth'),
         head='slab', head_w=340, head_h=270, ears='pointed', muzzle='hook', snout=0.6, nose='none', mask='face', body='pear', body_w=270, body_h=220, eye=46,
         eye_tall=1.05, eye_gap=140, eyes='round', iris='olga_nose', marks='spots', arm=104, accessories=('glasses',), clothes=('bow',)),
    polo=dict(name='Polo', colors=dict(skin='polo_fur', skin2='polo_light', nose='polo_nose', cloth='polo_cloth', accent='polo_cloth'),
         head='round', head_w=330, head_h=280, ears='round', muzzle='pointed', snout=0.9, nose='slab', tail='stub', body='pear', body_w=300, body_h=250, eye=30,
         eye_gap=132, clothes=('scarf',), accessories=('beanie',), hands='paw'),
    soneca=dict(name='Soneca', colors=dict(skin='soneca_fur', skin2='soneca_light', nose='soneca_nose', cloth='soneca_cloth', accent='soneca_cloth'),
         head='round', head_w=310, head_h=260, ears='none', muzzle='round', nose='button', mask='eyes', body='bean', body_w=230, body_h=230, eye=28,
         eye_gap=132, arm=150, whiskers=False, hands='paw', clothes=('bow',)),
    lua=dict(name='Lua', colors=dict(skin='lua_fur', skin2='lua_light', nose='lua_nose', cloth='lua_cloth', accent='lua_cloth'),
         head='egg', head_w=290, head_h=250, ears='none', muzzle='round', nose='button', tail='thick', body='pear', body_w=280, body_h=220, eye=38,
         eye_tall=1.2, eye_gap=128, fur=False, arm=96, clothes=('scarf',)),
    tata=dict(name='Tata', colors=dict(skin='tata_fur', skin2='tata_light', nose='tata_nose', cloth='tata_cloth', accent='tata_cloth'),
         head='egg', head_w=270, head_h=240, ears='none', muzzle='none', nose='dots', kind='animal', tail='stub', body='pear', body_w=290,
         body_h=230, neck=36, eye=34, eye_tall=1.2, eye_gap=116, fur=False, whiskers=False, clothes=('shell',), accessories=('cap',)),
    dina=dict(name='Dina', colors=dict(skin='dina_fur', skin2='dina_light', nose='dina_nose', cloth='dina_cloth', accent='dina_cloth', horn='dina_nose'),
         head='wedge', head_w=290, head_h=260, ears='pointed', muzzle='pointed', snout=1.0, nose='button', tail='stub', body='bean', body_w=220, body_h=220,
         neck=40, eye=36, eye_tall=1.3, eye_gap=120, marks='spots', accessories=('antlers',), clothes=('scarf',), lashes=True),
    lobo=dict(name='Lobo', colors=dict(skin='lobo_fur', skin2='lobo_light', nose='lobo_nose', cloth='lobo_cloth', accent='lobo_cloth'),
         head='wedge', head_w=340, head_h=250, ears='pointed', muzzle='pointed', snout=1.25, nose='slab', teeth='row', tail='fluffy', body='wedge', body_w=240,
         body_h=230, eye=32, eye_gap=140, clothes=('vest',), hands='paw'),
    mel=dict(name='Mel', colors=dict(skin='mel_fur', skin2='mel_light', nose='mel_nose', cloth='mel_cloth', accent='mel_cloth', mark='mel_nose', limb='mel_nose',
         ear_in='mel_light'),
         head='slab', head_w=340, head_h=250, ears='pointed', muzzle='round', nose='button', mask='face', tail='fluffy', body='pear', body_w=240,
         body_h=210, eye=34, eye_gap=140, marks='stripes', hands='paw', clothes=('bow',)),
    nanda=dict(name='Nanda', colors=dict(skin='nanda_fur', skin2='nanda_light', nose='nanda_nose', cloth='nanda_cloth', accent='nanda_cloth',
         limb='nanda_light'),
         head='egg', head_w=220, head_h=200, ears='none', muzzle='bill', snout=0.9, nose='none', hair='tuft', body='pear', body_w=280, body_h=210, neck=160,
         neck_w=50, legs=110, feet='paw', eye=32, eye_tall=1.2, eye_gap=92, fur=False, arm=96, brows='none', lashes=True, clothes=('bow',)),
    suri=dict(name='Suri', colors=dict(skin='suri_fur', skin2='suri_light', nose='suri_nose', cloth='suri_cloth', accent='suri_cloth'),
         head='pear', head_w=250, head_h=240, ears='round', muzzle='pointed', snout=0.8, nose='button', mask='eyes', tail='long', body='bean', body_w=180,
         body_h=280, eye=30, eye_tall=1.2, eye_gap=104, arm=120, clothes=('scarf',), hands='paw'),
    # ---- the garden: small animals. No arms on a snail, a snake, a worm; wings, a house and feelers are preset parts too
    caco=dict(name='Caco', colors=dict(skin='caco_fur', skin2='caco_light', nose='caco_nose', cloth='caco_cloth', accent='caco_cloth', mark='caco_nose', line='caco_nose'),
         head='egg', head_w=260, head_h=230, ears='none', muzzle='none', nose='dots', kind='animal', body='pear', body_w=250, body_h=170,
         eye=36, eye_tall=1.2, eye_gap=112, fur=False, feet='none', arms=False, back='house', accessories=('antennae',), whiskers=False),
    joca=dict(name='Joca', colors=dict(skin='joca_fur', skin2='joca_light', nose='joca_nose', cloth='joca_cloth', accent='joca_cloth', mark='joca_nose', line='joca_nose'),
         head='round', head_w=250, head_h=210, ears='none', muzzle='none', nose='dots', kind='animal', body='pear', body_w=300, body_h=220,
         eye=38, eye_gap=110, fur=False, clothes=('elytra',), accessories=('antennae',), whiskers=False, arm=90, arm_w=16, belly=True),
    bela=dict(name='Bela', colors=dict(skin='bela_fur', skin2='bela_light', nose='bela_nose', cloth='bela_cloth', accent='bela_light', mark='bela_nose', line='bela_nose', wing='bela_cloth'),
         head='round', head_w=250, head_h=230, ears='none', muzzle='none', nose='dots', kind='animal', body='bean', body_w=130, body_h=230,
         eye=38, eye_tall=1.25, eye_gap=108, fur=False, back='wings', accessories=('antennae',), whiskers=False, arm=90, arm_w=14, lashes=True,
         marks='rings'),
    zizi=dict(name='Zizi', colors=dict(skin='zizi_fur', skin2='zizi_light', nose='zizi_nose', cloth='zizi_cloth', accent='zizi_cloth', mark='zizi_nose', line='zizi_nose'),
         head='round', head_w=270, head_h=240, ears='none', muzzle='none', nose='dots', kind='animal', body='pear', body_w=240, body_h=210,
         eye=38, eye_gap=116, fur=False, back='beewings', tail='sting', marks='rings', accessories=('antennae',), whiskers=False, arm=90, arm_w=15,
         belly=False),
    lala=dict(name='Lala', colors=dict(skin='lala_fur', skin2='lala_light', nose='lala_nose', cloth='lala_cloth', accent='lala_cloth', mark='lala_nose', line='lala_nose'),
         head='round', head_w=280, head_h=250, ears='none', muzzle='none', nose='dots', kind='animal', body='bean', body_w=200, body_h=280,
         eye=40, eye_tall=1.2, eye_gap=118, fur=False, marks='rings', accessories=('antennae', 'flower'), whiskers=False, arm=70, arm_w=14,
         tail='stub'),
    sisi=dict(name='Sisi', colors=dict(skin='sisi_fur', skin2='sisi_light', nose='sisi_nose', cloth='sisi_cloth', accent='sisi_cloth', mark='sisi_nose', line='sisi_nose'),
         head='wedge', head_w=290, head_h=210, ears='none', muzzle='none', nose='dots', kind='animal', body='bean', body_w=150, body_h=250,
         eye=36, eye_tall=1.3, eye_gap=124, fur=False, feet='none', arms=False, tail='coil', marks='spots', whiskers=False, clothes=('bow',)),
    fifi=dict(name='Fifi', colors=dict(skin='fifi_fur', skin2='fifi_light', nose='fifi_nose', cloth='fifi_cloth', accent='fifi_cloth', mark='fifi_nose', line='fifi_nose'),
         head='egg', head_w=270, head_h=240, ears='none', muzzle='none', nose='dots', kind='animal', body='bean', body_w=170, body_h=210,
         eye=38, eye_gap=114, fur=False, accessories=('antennae',), whiskers=False, arm=100, arm_w=13, legs=24, belly=False, clothes=('scarf',)),
    mimo=dict(name='Mimo', colors=dict(skin='mimo_fur', skin2='mimo_light', nose='mimo_nose', cloth='mimo_cloth', accent='mimo_cloth', mark='mimo_nose', line='mimo_nose'),
         head='round', head_w=230, head_h=220, ears='none', muzzle='none', nose='dots', kind='animal', body='bean', body_w=190, body_h=260,
         eye=34, eye_gap=100, fur=False, feet='none', arms=False, marks='rings', whiskers=False, belly=False, accessories=('glasses',)),
    gafa=dict(name='Gafa', colors=dict(skin='gafa_fur', skin2='gafa_light', nose='gafa_nose', cloth='gafa_cloth', accent='gafa_cloth', mark='gafa_nose', line='gafa_nose'),
         head='wedge', head_w=280, head_h=220, ears='none', muzzle='none', nose='dots', kind='animal', body='bean', body_w=170, body_h=230,
         eye=40, eye_tall=1.3, eye_gap=130, fur=False, accessories=('antennae',), whiskers=False, arm=120, arm_w=13, legs=50, clothes=('vest',)),
    lilo=dict(name='Lilo', colors=dict(skin='lilo_fur', skin2='lilo_light', nose='lilo_nose', cloth='lilo_cloth', accent='lilo_cloth', mark='lilo_nose', line='lilo_nose'),
         head='round', head_w=270, head_h=230, ears='none', muzzle='none', nose='dots', kind='animal', body='bean', body_w=120, body_h=270,
         eye=44, eye_tall=1.2, eye_gap=124, fur=False, back='beewings', marks='rings', accessories=('antennae',), whiskers=False, arm=90, arm_w=13,
         tail='stub', belly=False),
)
# ---- body plans: not every animal is an upright body with two arms. The face kit is the same on all of them.
BIRD = dict(arms='wings', feet='talon', tail='feathers', legs=18)                      # wings for arms, talons, tail feathers
for _n in ('olga', 'lolo', 'tuca', 'flora', 'nanda'):
    SPECS[_n].update(BIRD)
SPECS['pingo'].update(arms='wings')                                                    # a penguin keeps its flat feet
CRAWL = dict(arms=False, feet='none', tail='none', yaw=52.0)                           # a long body on the ground behind a raised chest
SPECS['caco'].update(CRAWL, rear='slug', body_h=150, rear_len=1.5)                     # the snail carries its house on it
SPECS['lala'].update(CRAWL, rear='segments', body_h=170, body_w=190, rear_len=2.2, marks='none', arms=True)
SPECS['sisi'].update(CRAWL, rear='snake', body_h=210, rear_len=2.6)
SPECS['mimo'].update(CRAWL, rear='slug', body_h=170, rear_len=1.9)
FLY = dict(rear='abdomen', feet='dangle', legs=120, yaw=44.0)                          # in the air: a thorax, an abdomen behind, legs hanging
SPECS['zizi'].update(FLY, body_w=200, body_h=150, tail='sting', rear_len=1.3, marks='none')
SPECS['bela'].update(FLY, body_h=150, rear_len=2.2, marks='none', tail='none')
SPECS['lilo'].update(FLY, body_h=140, rear_len=3.4, marks='none', tail='none')
SPECS['fifi'].update(rear='abdomen', rear_len=1.7, yaw=46.0, tail='none')              # an ant walks: abdomen behind, feet on the ground
SPECS['lele'] = dict(SPECS['caco'], name='Lele', back='none', rear_len=2.0, accessories=('antennae',),
                     colors=dict(SPECS['mimo']['colors'], skin='lala_fur', skin2='lala_light', mark='lala_nose', line='lala_nose'))   # a slug: no house
QUAD = dict(rear='haunch', arms=False, legs=64, yaw=50.0)                              # four legs: a barrel and hind legs behind the chest
for _n in ('tito', 'zuzu', 'tigo', 'popo', 'lobo', 'gigi'):
    SPECS[_n + '4'] = dict(SPECS[_n], **QUAD)
SPECS['gigi4'].update(rear_len=1.5)
SPECS['popo4'].update(legs=40, rear_len=1.5)
CAST = {n: presets.build(s, PAL) for n, s in SPECS.items()}
GROUPS = dict(zoo1=['tito', 'gigi', 'zuzu', 'tigo', 'kiko', 'gogo'], zoo2=['popo', 'rino', 'bambu', 'koa', 'juju', 'pingo'],
              zoo3=['flora', 'croco', 'lolo', 'tuca', 'olga', 'polo', 'soneca'], zoo4=['lua', 'tata', 'dina', 'lobo', 'mel', 'nanda', 'suri'],
              zoo5=['caco', 'joca', 'bela', 'zizi', 'lala'], zoo6=['sisi', 'fifi', 'mimo', 'gafa', 'lilo', 'lele'], zoo7=['tito4', 'zuzu4', 'tigo4', 'popo4', 'lobo4', 'gigi4'])
