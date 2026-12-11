---
name: Vector arcade
status: built
good_for: retro game jokes, space and science, synth music, a countdown, a high-score moment
mood: dark arcade, electric, 1980
brand: styles/vector-arcade/brand.json
preview: docs/img/style-vector-arcade.jpg
---
Glowing lines on a black tube and nothing else: every shape is a bright outline drawn by a beam, with bloom and a curved screen.

- **Palette**: green `primary`, cyan `secondary`, magenta `accent` on pure black. One colour a shot is truest to the machines; three is the maximum.
- **Line**: `"manner": "hud"` with no tint and no brackets (`tint` 0.03, `brackets` 0): line only, 2.4 px.
- **Type**: Audiowide for display, Share Tech Mono for text (both OFL), drawn as lines of light.
- **Texture**: strong `glow`, `crt` with a little curve and no colour split, a vignette.
- **Motion**: things rotate, scale and fly as rigid wireframes; explosions are a few lines flying apart. Sharp, fast, no easing on hits.
- **Watch for**: filled shapes do not exist here: anything that needs a fill to read (a chart bar, a face) must be redesigned as lines.
