---
name: Soft 3D
status: recipe
good_for: toys, kids, playful consumer products
mood: squishy, bright, tactile
---
Rounded forms that look like clay or plastic, lit from the top left, with soft contact shadows and a shallow
depth of field.

- **Tokens**: pastel `bg`, saturated toy colours. Fonts, for example Fredoka or Baloo 2. `outline: 0`.
- **Manner to build**: start from the lit cartoon's `shade.py` (light side, shadow side, highlight, contact
  shadow), with rounder forms, a stronger highlight and a rim light.
- **Finish to build**: a soft blur on the far layers (depth of field), parallax between layers, `fx.tilt` for
  the camera turning in space.
- **Motion**: squash and stretch on landings, a slow settle (`C.spring`). It is still drawn in 2D: for real 3D
  models, pair the kit with a 3D tool.
