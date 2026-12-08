---
name: Lit cartoon
status: ready
good_for: stories with characters and places, music videos
mood: warm, storybook, comic
example: examples/goat-on-my-car
brand: examples/goat-on-my-car/brand.json
preview: docs/img/goat-on-my-car.jpg
---
Shapes that look lit: every form has a light side, a shadow side, a highlight and a soft contact shadow. A sky
that changes with the time of day, comic panels, lettering with a dark edge (Bangers, Space Grotesk, Unbounded).

- **Tokens**: a warm cream, a deep maroon edge, gold, plus every scene colour named (`sky`, `teal`, `night`...).
  `outline: 0`.
- **Manner**: the example's own `shade.py` (`form`, `lit`, `ground`, `gleam`) and `lettering.py`. A film in this
  style copies them, or moves them into `motionkit/` the second time they are used.
- **Finish**: a sideways shake and a tilt in space on the hits (`fx.shift`, `fx.tilt`), colour split and flash,
  vignette, light grain.
- **Motion**: characters act (a named expression a shot), the world drifts, impacts kick the picture.
