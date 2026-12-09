# Decisions

Calls made for the owner, with the options that were not taken, so any of them can be revisited. Newest first.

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
