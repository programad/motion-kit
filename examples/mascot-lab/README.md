# Mascot lab

Rive-style animation tried on four original soft, borderless mascots drawn by one class (`cast.Mascot`: Pom the
bear cub, Pip the chick, Mochi the bunny, Fig the frog): bones that bend one body, a body that jiggles, stub arms
that trail, spring ears, a head turn, a state machine of feelings and phoneme lip sync. Findings:
`docs/MASCOT-RIG.md`.

```
python examples/mascot-lab/cast.py out/cast              # one wide review sheet per mascot
python examples/mascot-lab/lab.py --sheet out/lab        # eight stills per clip
python examples/mascot-lab/lab.py --page out/lab-page    # a page that plays every clip live, with sound
```

Lip sync needs `espeak-ng` on PATH for phonemes (letters otherwise); the comparison clip also uses Rhubarb Lip
Sync when `RHUBARB` points at its binary. The sung and spoken audio come from the goat-on-my-car and kerfuffle
examples. A Portuguese clip takes its audio on the command line (`--pt-audio`, `--pt-words`); none is in git.
