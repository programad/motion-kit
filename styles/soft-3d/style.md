---
name: Soft 3D
status: built
good_for: toys, kids, playful consumer products, friendly app promos
mood: cuddly, tactile, lit like a product shot
brand: styles/soft-3d/brand.json
preview: docs/img/style-soft-3d.jpg
---
Shapes that look moulded: each one lit from the top left, shaded on the far side, with a bright inner edge, a dark one opposite, and a soft contact shadow under it.

- **Palette**: a pale lilac page and candy colours: pink `primary`, aqua `secondary`, honey `accent`, lavender `soft`. The manner makes each colour's light and dark side itself, so tokens are the mid-tones.
- **Line**: `"manner": "soft3d"`: no outline. `manner_opts`: `round` (how strongly a shape is lit and shaded, 0.5), `lift` and `dark` (the contact shadow). The shadow is soft and belongs to the look; it is never a hard offset. Very round corners (`radius: 36`).
- **Type**: Titan One for display, Poppins SemiBold for text (both OFL).
- **Texture**: `finish`: a faint vignette, almost no grain: the surfaces are smooth.
- **Motion**: squash and stretch (`core.squash`), springy arrivals (`out_back`), slow turns of the whole picture with `fx.tilt`, layers at their own depth (`depth.py`).
- **People**: People drawn with `look.character` are modelled softly: clothes in a smooth ramp of faint strokes (no bevel band), faces in their own soft skin light.
- **Watch for**: the kit draws in 2D, so the light is the same on every shape and nothing casts a shadow on a neighbour; large walls and floors are only graded, not rounded.
