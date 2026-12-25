# Mascot lab

Rive/Spine-style character animation tried on four original puppets (`cast.py` on `motionkit.puppet`): Miso the fox,
Bibo the penguin, Tuck the dinosaur and Lia, a child. Each is a short design record, posed in 3D and drawn flat with
no outline, so one rig gives every angle and every cycle: a turntable, a pointer-follow grid, a walk that turns and
waves, walk and run cycles, poses and feelings as cross-fading states, and phoneme lip sync (sung, spoken, three
methods). Findings: `docs/MASCOT-RIG.md`.

The animals drawn one by one are the current direction: the owl (`critters.py`), the bee (`bee.py`) and the snail
(`snail.py`), each with its own anatomy and a real front, back and side. They stand, act, talk, sing and dance, travel,
and turn all the way round (the `critters*` clips). The owl is round, so its drawing slides round it with side drawings as
keys; the bee and the snail are long, so their bodies have a place in space (`motionkit.turn`). The owl's legs, tail and beak
and the bee's legs and wings are limbs in space (`motionkit.anatomy`): what is nearest is what is painted.

`beasts.py` is that rule on whole animals, from two legs to twenty: a flamingo, a fox, a dragon, a ladybird, a spider, an
octopus and a centipede, each grown from its forms in 20 to 40 lines (the `beasts` clip). They are test animals, plainer than the
three above.

`troupe.py` is a varied cast grown the same way and dressed by hand: Gloop (a one-eyed little monster), Bramble (a tall shaggy
monster), Wisp (a ghost), Nina (a small child), Otto (a tall man), Mimi (a cat) and Tux (a penguin), with soft shading. One
repertoire acts all seven (`troupe.Member(name).do('wave', t)`; the `troupe` and `troupe_turn` clips).

```
python examples/mascot-lab/critters.py out/critters      # their checks, then sheets: whole, poses, twelve directions
python examples/mascot-lab/critters.py --check           # only the checks
python examples/mascot-lab/beasts.py out/beasts.png      # the grown animals from twelve sides, and their layer check
python examples/mascot-lab/troupe.py out/troupe          # the troupe together, from 16 sides, in every action (--check)
python examples/mascot-lab/crew.py out/crew              # the mascots built from presets (--zoo: the animals)
python examples/mascot-lab/cast.py out/cast              # per character: angles, feelings and poses sheets
python examples/mascot-lab/capi.py out/capi              # Capi, the drawn mascot: the drawing with every point, and its poses
python examples/mascot-lab/lab.py --sheet out/lab        # eight stills per clip
python examples/mascot-lab/lab.py --page out/lab-page    # a page that plays every clip live, with sound
python examples/mascot-lab/lab.py --mp4 out/lab-mp4      # a small video per clip, for a phone (--only names some)
python examples/mascot-lab/lab.py --pops                 # every frame of every clip: fails on a layer flip or a jump
                                                         # (with --page or --mp4: in what it records, so nothing is drawn twice)
```

Lip sync needs `espeak-ng` on PATH for phonemes (letters otherwise); the comparison clip also uses Rhubarb Lip
Sync when `RHUBARB` points at its binary. The sung and spoken audio come from the goat-on-my-car and kerfuffle
examples. A Portuguese clip takes its audio on the command line (`--pt-audio`, `--pt-words`); none is in git.
