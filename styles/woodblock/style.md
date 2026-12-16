---
name: Woodblock print
status: built
good_for: travel, seasons, nature, tea and food, calm narrated stories, a poem
mood: still, crafted, a print pulled by hand
brand: styles/woodblock/brand.json
preview: docs/img/style-woodblock.jpg
---
A print pulled from carved boards: the grain of the wood shows in every colour, each colour is wiped deeper toward the top of its shape, a band of indigo fades down the sky, and a calm key line swells on the side away from the light.

- **Palette**: indigo `ink` and `secondary`, vermilion `primary`, ochre `accent`, grey-green `soft` on unbleached paper. The backdrop wipes `secondary` across the top of the sheet and `accent` along its foot, graded to bare paper.
- **Line**: the `woodcut` manner (`motionkit/manners.py`): a flat colour, graded darker from its top (`fade` 0.5), the board's grain running level through it (`grain` 7 px), and an indigo key line (`key` 2.6 px) that gains weight on its lower right (`swell` 2.2 px). Near-black shapes keep a pale line. Cards stay plain so words read.
- **Type**: Crimson Text Bold (OFL). Display type is graded toward its foot and carries the grain; text sizes are printed plain.
- **Texture**: `fibres` 0.45 (long paper fibres, still), paper 0.05, grain 0.012. The grain of the wood is drawn by the manner and holds on to each shape.
- **Motion**: very little: slow pans across a wide picture, weather (snow, rain, mist) drifting over it. Nothing boils.
- **Watch for**: the indigo band is deepest in the top tenth of the frame: keep small dark type out of it. The manner grades every colour, so do not add gradients or glow of your own. People drawn with `look.character` take the grain and the inks of the blocks; a bare `figure.person` keeps its flat colours.
