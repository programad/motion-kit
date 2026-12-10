---
name: Flat vector
status: ready
good_for: clean corporate explainers, onboarding, story music videos with characters and places
mood: clear, modern, quiet; warm at night
brand: styles/flat-vector/brand.json
preview: docs/img/flat-vector.jpg
---
No outline, no shadow, geometric shapes, generous space, one accent colour that points at what matters.

- **Tokens**: white or light grey `bg`, a dark text colour, one brand primary, two soft supporting tints. Fonts,
  for example Inter or Poppins. `outline: 0`, `shadow: [0, 0]`, `pattern: none`, `grain: 0`.
- **Manner**: `motionkit/look.py` already draws it with outlines and shadows off; add simple gradients only if
  the brand has them.
- **Finish**: none, or a light vignette (0.16) and grain (0.012) to hold a long film together.
- **Lyrics and captions**: `lyrics.Block(..., style='band')`: each row on a solid ink strip, so type reads on any
  picture without a shadow.
- **Ready since** its first film, a two-minute Christmas music video with a cast of people, a floating robot and
  six places (night street, living room, stall), was approved. Its tokens are `brand.json` here: a night palette
  (navy, warm wall, red, teal, gold) with Archivo Black and Permanent Marker (both OFL, in `fonts/`). For a light
  corporate version keep the manner and swap the colours.
- **Motion**: clean `out_cubic`, small overshoot at most; shapes morph and slide rather than pop.
