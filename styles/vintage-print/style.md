---
name: Vintage print
status: built
good_for: heritage brands, history, food, crafts, festival posters
mood: warm, printed by hand, a little off register
brand: styles/vintage-print/brand.json
preview: docs/img/style-vintage-print.jpg
---
A three-colour risograph on cream paper: every colour is a mix of the same three inks laid as halftone dots at different angles, each plate a little off register.

- **Palette**: three inks and the paper, nothing else: red `primary`, blue `secondary`, yellow `accent` on a cream `bg`. Every other token (the dark `ink`, greens, browns, skin) prints as an overlap of the three, so pick tokens the inks can mix; a colour outside their range prints dark.
- **Line**: the kit's default flat manner, no outline, no shadow. Shapes meet edge to edge and the misregistration draws a thin light or dark seam between them.
- **Type**: Abril Fatface for display, Old Standard for text (both OFL). Type prints in one ink where it can (the red title): it stays sharp.
- **Texture**: `finish`: `riso` (`inks`, `paper`, dot `cell` 6, `misreg` 4 px; raise `kick` on a hit to throw the plates apart for a moment), paper tooth, a faint vignette.
- **Motion**: cuts and slides; a slight weave of the whole frame (`fx.shift` by a pixel or two on twos) sells the print.
- **Watch for**: `paper` cards are the page itself, so give a card an edge or a colour; check every skin tone on the sample sheet, dark skins print very dark with these inks; small type in a mixed colour gets a dotted edge.
