---
name: Teletext
status: built
good_for: news and weather parodies, sports results, TV nostalgia, announcements with a wink
mood: page 100, 1983, blocky and proud
brand: styles/teletext/brand.json
preview: docs/img/style-teletext.jpg
---
Eight pure colours in chunky blocks on black: the pages a television used to show at night.

- **Palette**: black, white, red, green, blue, yellow, cyan, magenta and nothing between. Cards are blue with white or yellow type.
- **Line**: the default drawing, no outline; the finish `pixelate` (`cell` 12: 160 by 90 blocks) on the eight colours.
- **Type**: Press Start 2P for headers, VT323 for text (both OFL). Headers in a coloured band across the top, a page number in the corner.
- **Texture**: the blocks, and faint scanlines.
- **Motion**: pages reveal line by line from the top; numbers tick; one flashing word at most.
- **Watch for**: text must be big: at 12 px blocks a letter needs 80 px of height. Use the blocks for pictures and draw small text after the finish.
