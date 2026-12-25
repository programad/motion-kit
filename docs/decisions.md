# Decisions

Calls made for the owner, with the options that were not taken, so any of them can be revisited. Newest first.

## 25 Dec 2026

### The four example films with flickers are rendered again, with their seams (#40)
- **Chosen:** Kerfuffle, One User, There's a Goat on My Car and the three thank-yous are rendered again without the
  one-frame changes, and with the seam that three of them got on 17 Dec: an iris at 15.4 s in Kerfuffle, a clock wipe at
  129.3 s in One User, a dissolve at 133.3 s in the goat film. The owner approved the films before those seams; told
  where each one is, the owner accepted the new versions the same day.
- **Not taken:** plain cuts at the three places (they were the approved version, but the craft check asks a film over 20 s
  for one designed seam). To go back: empty that film's `SEAMS`, give it the check's exception, render and replace it.

## 21 Dec 2026

### Every film fades in and out, unless it says otherwise
- **Chosen:** `render.FADES = (0.5, 1.5)` for a film that sets none, because the owner asked for it on every video and it
  was forgotten more than once. The demos whose last words landed too late for a 1.5 s fade got a shorter one in their
  file; three (Kerfuffle, Type Reel, Thank you) hold their last picture for one second more instead.
- **Not taken:** a check that only reports a missing `FADES` (one more thing to forget); fading the frames themselves (the
  hook check looks at frame 1, and it must be a full picture).

### Rendered colours are BT.709 and say so
- **Chosen:** frames are converted with the HD matrix and the file is tagged with it. Before, ffmpeg used the old
  standard-definition matrix and left no tag, so a player that assumes HD showed a green of 26, 178, 76 as 13, 156, 74.
  Now it is within 2 levels. Greys never moved. Files rendered before keep the shift until they are rendered again.
- **Not taken:** a 4:4:4 master (many players and phones do not open it).

### One gain for the whole mix
- **Chosen:** the mix is measured, then turned up or down once to -14 LUFS, with a limiter for the peaks. ffmpeg's
  `loudnorm` in one pass moved the level by 1.2 dB within a song's first minute; the gain is now within 0.1 dB.
- **Not taken:** `loudnorm` in two passes: when one gain would push a peak over the limit (a voice, mostly) it goes back to
  moving the level.

### Old beat maps stay as they are
- **Chosen:** the beat finder ran 24 to 28 ms early and is corrected, but the maps of One User and the Kerfuffle bed are
  left alone: their films are approved, the error is under one frame, and new maps would move every cut.
- **Not taken:** making them again (it would change approved films).

### Every check runs on every core at once
- **Chosen:** `--check` puts all its checks in one pool of processes, split by stretch of film where a check draws many
  frames, and prints the findings in the same order as before. On a film with broken things in it the findings were the
  same as from the old one-by-one run. It counts, because a check that takes ten minutes gets skipped.
- **Not taken:** fewer frames per check (it would find less); threads (cairo and the kit's state are per process).

### A shared random generator is checked by reading the code
- **Chosen:** `craft.late_draws` reads the code for a number drawn after an item may be skipped: in a film's own files on
  every `--check`, in the kit and the scenes in `tests/test_random.py`. It found the bug in the sparks, puffs, confetti,
  splash and flying papers. It fails the check and does not only warn: no example film had one. A skip that never changes during
  a film says so in a comment.
- **Not taken:** one generator per item everywhere (it would change how every approved film looks); a check on the drawn
  frames (a spark that jumps looks like a spark that is new).

### The flickers in four approved films are fixed, not listed
- The first file check (10 Dec) found one-frame changes in Kerfuffle, One User, the goat film and Thank you, and each
  film listed them as known. The owner chose to have them fixed, with a preview of each film before any new render.
- **Chosen:** the same pictures and the same timing, with the changes eased: faces follow a plan, cards and bubbles
  swell in and still land on their word, counters roll. Two were real faults: the "hill wipe" of the goat film was
  grass drawn hundreds of times too big for eleven frames (a division by the depth still in sight), and the wall of
  sleeping members in Kerfuffle was too narrow to wrap out of sight. The goats now set off in another order and end
  in the same places. The lists are gone; One User keeps two entries, for what is meant.
- **Not taken:** wider thresholds (they would hide the same faults in the next film); fading the goats through each
  other (see-through bodies in the middle of the picture).

### The file check can run without a file
- **Chosen:** `forensics --draw film.py` draws the frames at half size and makes them as small and as light as the
  decoded ones (a test compares the two), so it names the same moments as the rendered file.
- A dip is now measured inside its own shot. It used to average across the cut, so a dark scene that opens on an empty
  screen after a bright one read as a dip.
- The check reads each colour as well as grey since 25 Dec. The first finished files of these four films showed eight
  changes that grey could not: a wall of tiles that all changed colour, a puddle that vanished, cards that turned over.
- **Not taken:** quarter size, which is faster, but a shake or a tilt in `post()` then moves by whole pixels and
  reads as 17 jumps that are not in the film.

### An empty branch is named, not failed
- **Chosen:** `tools/check_history.py` lists a branch that holds nothing beyond `main` and passes. A cloud session's harness
  makes one on its own and cannot delete it, so the check failed on every push and was read past. A branch with one commit of its own still fails.
- **Not taken:** ignoring branches by name (a real one could carry that name).

## 10 Dec 2026

### Transitions are drawn by cairo between two live shots
- **Chosen:** during a seam both shots are drawn into groups (each under the camera held inside its own shot, so a
  cut in the camera never leaks into the overhang) and laid together with masks, transforms and gradients. Both keep
  moving. Thirteen kinds: dissolve, wipe, brush, iris (any shape), whip (a real box-blur smear along the move), push,
  veil (mist, smoke, snow), flash, leak, wind, match, paint (darkest first, from the pixels), page (a comic page turned, its back in paper). The picture laid first
  carries its edge pixels past its edge, so a moved picture never leaves a hairline of bare canvas.
- **Not taken:** compositing two finished frames in numpy (no safe check or containment during the seam, and twice
  the post() cost); freezing the outgoing shot on its last frame (the world would stop); a paint-in at the very start
  of a film (it breaks the hook rule: frame 1 is a full, moving picture); GPU shader transitions (the kit is CPU 2D).
- **Seams are not required on every cut.** A check that every cut has a seam would fail every film made so far and
  punish smash cuts; it is a rule for the writer and a sheet to review instead.

### The bare-canvas check covers the whole picture, not only its edges
- **Chosen:** every pixel must be opaque, every half second and every 1/15 s while the camera moves or a seam runs.
  It found a hairline between the wall and the floor of the standup scene at small sizes (two rectangles that only
  touched), and one between the split screen's two clipped halves; both are fixed by drawing the one behind under
  the other. `scenes --check` now tries every framing for it.
- **Not taken:** per-scene `OVERSCAN` declarations (the check finds the real need on the frames; a number would
  drift from the drawing).

### Forensics thresholds
- **Chosen:** frames at 160x90 grey in a 16 x 9 grid; a pop is a cell whose mean change is over 22 grey levels in
  one frame while it and the cells around it were calm (under a quarter of that) the two frames before and after;
  a jump is a whole-picture change 5 times the frames around it and over 8 levels; frozen is no pixel changing more
  than 3 levels for over 1.5 s; a dip leaves its neighbourhood by 18 % and comes back. Cuts (the shots' and the
  camera's own), seams, punches and shakes are skipped. Set on the kit's own renders: Kit Tour, Emotion Reel and the
  new Seams pass; a fast puck and a leaping blob no longer count as pops (they arrive from the next cell).
- **Found and fixed:** in the shared scenes, city lights, sticky notes, mugs, red code lines and notifications that
  switched in one frame, and a terminal log that jumped a whole line at a time (late-night desk, terminal, phone).
- **Found and left for a later round** (fixed on 21 Dec, see above): the Kerfuffle promo (expressions that swap in one frame, a bar label, karaoke
  words that darken in one frame, the last digits of the counter), One User (small jumps and pops in the later
  verses) and the goat film (a goat's head at 101.7 s, the end of the hill wipe at 125.2 s).
- **Not taken:** stopping the render itself (the file is written, then the delivery stops: the frames cost minutes);
  a perceptual model (slow, and the grid finds what a viewer sees at phone size).

### A bed made in code gives its own beats
- **Chosen:** `music.grid(dur, mood, bpm)` returns the beats and bars exactly as `music.bed` lays them, and a demo
  cuts on those. The beat finder, run on a bed, locked onto the off-beat hats and keys (fit 9.4 against 1.8 for the
  half-beat shift), so its bars sat on "the and of three".
- **Not taken:** louder kicks in the bed (it would stop being a quiet bed); a `--downbeat` shift by hand (fragile).

### Sync is measured against the song, not the mix
- **Chosen:** the film's sound is cross-correlated with its first `AUDIO` entry (placed at its `start` and `skip`),
  or with the bed made again, over 20 s at the start and 20 s at the end (drift), with the sound stream's own start
  time taken into account; over 20 ms fails. A 60 ms delay is measured as 59 to 60 ms.
- **Not taken:** measuring the first and last word on the rendered audio (the offset at both ends already covers it,
  and words are placed from the same song).

## 9 Dec 2026

### A mullet is short at the sides and long at the back
- **Chosen:** the sides stay above the ear (the ear and the temple show in a side view) and the hairline drops only
  well round the back; the long part falls from the nape only, narrow and set back, so from the front it shows as a
  little hair beside the neck and from the side as a tail behind it. The hair mass hugs the skull (`volume` 1.0).
- **Not taken:** a full mass to the jaw on all sides (read as a bob); a long fall as wide as the head (read as long
  hair from the front); shaved sides (a separate cut, can be a later option).

### A bun from behind shows hair combed up into it
- **Chosen:** from behind, a few lines run from the nape up into a wound knot (a shade darker, with its wraps), so
  it reads as hair gathered into a bun and not as a ball on the head.
- **Not taken:** a bigger knot alone (still read as a ball); a hair tie or pins (one more thing to keep on model).

### Cards and words may pump on the beat, by choice
- **Chosen:** `Track.pump(t)` gives a scale (about +1 %) and a glow (0..1) that ease up in 0.05 s on each beat and
  settle within 0.3 s. It is opt-in, for one card or word at a time. Characters never pump, and props still never
  dance: that stays the default (`docs/RULES.md`, Motion).
- **Not taken:** pumping every card on every beat (the whole frame throbs); a bigger pump of 3 to 5 % (reads as a
  bounce); no pump at all (the earlier rule; cards felt dead on songs with a strong beat).

### The demos are rendered again and the README videos replaced
- **Chosen:** the Kit Tour, the Scene Tour and the emotion reel are rendered with the latest figures and music beds,
  and their README videos replaced the same way as before: a web copy under 10 MB uploaded as a GitHub attachment
  of this repo, with no issue or comment posted and no video in git.
- **Not taken:** release assets (one more place to keep in step); keeping the older videos until a later round
  (the README would show figures the kit no longer draws).
