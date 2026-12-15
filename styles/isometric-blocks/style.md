---
name: Isometric blocks
status: built
good_for: how a system works, product architecture, data and infrastructure, onboarding, a clean launch film
mood: precise, friendly, built from parts
brand: styles/isometric-blocks/brand.json
preview: docs/img/style-isometric-blocks.jpg
---
Every shape is a slab standing on isometric paper: its face flat in its own colour, its top lit, its side dark, pushed back at 30 degrees, with a fine light edge where the face meets the top and a soft flat shadow behind it.

- **Palette**: a pale cool `bg`, white `paper`, navy `ink`, electric blue `primary`, teal `secondary`, amber `accent`, lilac `soft`. Tokens are the colours of the faces; the manner makes each top (lighter) and side (darker) itself.
- **Line**: `"manner": "blocks"`: no outline. `depth` 16 px (a slab never goes back further than 0.3 of its lesser side, so a thin bar stays a thin bar), `angle` 30, `edge` 0.5 (the light line on a face's upper and right edges), `cast` 0.14 (the shadow). Walls are built from the shape's real edge, so discs, pills, speech bubbles and letters all get them; display type is solid letters. Walls and floors (over 0.45 of the screen) stay flat. The backdrop is isometric paper that drifts slowly along one of its lines.
- **Type**: Unbounded Black for display, Space Grotesk Bold for text (both OFL).
- **Texture**: `finish`: `sidelight` 0.1 (one soft lamp at the upper left, the side the tops are lit from: the frame is a little lighter and warmer there, darker and cooler opposite), grain 0.006. Clean on purpose.
- **Motion**: slabs rise out of the paper (grow from the base with `out_back`), slide along the 30 degree lines, stack one on another; a camera move along a grid line suits it.
- **Watch for**: faces stay frontal, as the labels of an isometric diagram do; the kit does not turn a scene into a true isometric view. A slab does not know what stands behind it: its walls cover whatever was drawn before, 14 px up and to the right, so leave that room between neighbours. Type on a slab's face reads as on any card.
