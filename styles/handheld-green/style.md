---
name: Handheld green
status: built
good_for: game nostalgia, chiptune songs, a level or a quest as a metaphor, an 8-bit recap
mood: 1989, pocket-sized, four shades of pea green
brand: styles/handheld-green/brand.json
preview: docs/img/style-handheld-green.jpg
---
Four shades of green and big square pixels: the screen of an early handheld console.

- **Palette**: exactly four greens, light to dark. The finish allows nothing else, so design in four tones.
- **Line**: the default drawing with a dark outline 4, which lands as a one-pixel line.
- **Type**: Press Start 2P and Silkscreen Bold (OFL).
- **Texture**: `pixelate` (`cell` 6: 320 by 180) on the four greens with a little dither; no grain.
- **Motion**: stepped (`core.on_steps`), tile-by-tile scrolling, blinking cursors, two-frame walk cycles.
- **Watch for**: four tones only: neighbours need different tones or they merge.
