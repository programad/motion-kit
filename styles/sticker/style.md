---
name: Sticker
status: ready
good_for: product promos, friendly explainers, app screens
mood: bright, friendly, cheeky
example: examples/kerfuffle
brand: examples/kerfuffle/brand.json
preview: docs/img/kerfuffle.jpg
---
The one style with heavy borders, by choice. Flat colours, a bold ink outline around every shape, a hard offset shadow, a drifting dot backdrop. Rounded
display type (Lilita One) over a clean sans (DM Sans). Things land with a little overshoot.

- **Tokens**: a cream background, a dark ink, one warm and one cool primary, a yellow accent. `outline: 6`
  with `bold_outline: true` (the heavy line is this style's own choice), `shadow: [8, 8]`, `pattern: dots`.
- **Manner**: `motionkit/look.py` as it ships (`look.block` draws every shape).
- **Finish**: light grain.
- **Motion**: `C.land` with `out_back`, camera punches on the big words.
