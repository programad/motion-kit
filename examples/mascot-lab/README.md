# Mascot lab

Rive/Spine-style character animation tried on four original puppets (`cast.py` on `motionkit.puppet`): Miso the fox,
Bibo the penguin, Tuck the dinosaur and Lia, a child. Each is a short design record, posed in 3D and drawn flat with
no outline, so one rig gives every angle and every cycle: a turntable, a pointer-follow grid, a walk that turns and
waves, walk and run cycles, poses and feelings as cross-fading states, and phoneme lip sync (sung, spoken, three
methods). Findings: `docs/MASCOT-RIG.md`.

```
python examples/mascot-lab/cast.py out/cast              # per character: angles, feelings and poses sheets
python examples/mascot-lab/capi.py out/capi              # Capi, the drawn mascot: the drawing with every point, and its poses
python examples/mascot-lab/lab.py --sheet out/lab        # eight stills per clip
python examples/mascot-lab/lab.py --page out/lab-page    # a page that plays every clip live, with sound
python examples/mascot-lab/lab.py --pops                 # every frame of every clip: fails on a layer flip or a jump
```

Lip sync needs `espeak-ng` on PATH for phonemes (letters otherwise); the comparison clip also uses Rhubarb Lip
Sync when `RHUBARB` points at its binary. The sung and spoken audio come from the goat-on-my-car and kerfuffle
examples. A Portuguese clip takes its audio on the command line (`--pt-audio`, `--pt-words`); none is in git.
