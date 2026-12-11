---
name: Engraving
status: built
good_for: history, finance, institutions, literature, a mock-serious joke
mood: formal, old, a banknote or an encyclopedia plate
brand: styles/engraving/brand.json
preview: docs/img/style-engraving.jpg
---
The picture cut in lines: one dark ink on cream, tone made by parallel lines that swell in the shadows and are crossed by a second set where it is darkest.

- **Palette**: the film is drawn in muted colours (oxblood, deep green, brass) but prints in one ink, so only lightness survives: choose tokens by how dark they are. `ink` and `bg` name the two printed colours.
- **Line**: the default manner with a fine outline (`outline: 2.5`), square corners. No shadow.
- **Type**: Playfair Display SC for display, Old Standard for text (both OFL). Dark type on light paper stays solid.
- **Texture**: `finish`: `engrave` (`pitch` 6.5 px between lines, `angle`, `cross`: how dark before the second set starts), paper tooth, a vignette.
- **Motion**: slow and stately: pans across a plate, things unveiled by a wipe, numbers that tick over.
- **Watch for**: mid-grey type breaks into lines and cannot be read: words are `ink` on `paper` or `paper` on `ink`, 34 px and up.
