# Mascot lab

Rive/Spine-style animation tried on one original mascot, Sprout: bones that bend one vector outline, spring ears,
IK arms, a parallax head turn, a state machine of feelings and phoneme lip sync. Findings: `docs/MASCOT-RIG.md`.

```
python examples/mascot-lab/cast.py out/cast.png          # the review sheet: faces, mouth shapes, turns, squash
python examples/mascot-lab/lab.py --sheet out/lab        # eight stills per clip
python examples/mascot-lab/lab.py --page out/lab-page    # a page that plays every clip live, with sound
```

Lip sync needs `espeak-ng` on PATH for phonemes (letters otherwise); the comparison clip also uses Rhubarb Lip
Sync when `RHUBARB` points at its binary. The sung and spoken audio come from the goat-on-my-car and kerfuffle
examples. A Portuguese clip takes its audio on the command line (`--pt-audio`, `--pt-words`); none is in git.
