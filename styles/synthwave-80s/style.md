---
name: 80s synthwave
status: recipe
good_for: music, retro launches, anything that wants neon
mood: nostalgic, cool, night drive
---
Neon on near-black, a sunset striped with horizontal cuts, a grid floor running to the horizon, chrome lettering.

- **Tokens**: near-black blue `bg`, magenta, cyan, sunset orange to pink. Fonts, for example Monoton or Orbitron
  for display and a clean sans for text (open licences, from Google Fonts with their licence files).
  `outline: 0`, `shadow: [0, 0]`.
- **Manner to build**: neon strokes (a bright core line over a wide soft line of the same colour), chrome type
  (a vertical gradient with a hard horizon line), a perspective grid floor that scrolls toward the camera.
- **Finish**: `fx.glow` and `fx.scanlines` are in the kit (the tour's neon shot), with `fx.rgb_split` for a little
  colour split. Still to build: the neon stroke manner, chrome type and the grid floor.
- **Motion**: slow, smooth (`inout`); the grid and the sun carry the beat, not the type.
