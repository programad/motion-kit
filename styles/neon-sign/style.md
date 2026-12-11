---
name: Neon sign
status: built
good_for: night life, music, openings and closings, bars, a single big word
mood: late, electric, a sign buzzing over a wet street
brand: styles/neon-sign/brand.json
preview: docs/img/style-neon-sign.jpg
---
Glass tubes on a dark brick wall: every shape is a glowing line in its colour with a pale hot core, titles are lit script, and the wall picks up the light.

- **Palette**: near-black aubergine `bg`, and tube colours: pink `primary`, cyan `secondary`, yellow `accent`, violet `soft`. Two tube colours per shot read as a sign; five read as a fair.
- **Line**: `"manner": "neon"`: a 5 px tube with three halos (`manner_opts`: `tube`, `tint`: how much colour fills the inside). `paper` cards are lit panels (a lightbox) so type on them reads.
- **Type**: Pacifico for display (a bent-tube script), Poppins Medium for text (both OFL). Display type gets its own halo.
- **Texture**: `finish`: a strong glow (0.7), a deep vignette, light grain. The backdrop is a still brick wall, a little brighter in the middle.
- **Motion**: tubes switch on with a flicker (`neon.tube_text(flicker=...)`), buzz, and go out one letter at a time; the camera stays slow.
- **Watch for**: a dark prop is only its faint line; a shape that must read as solid needs a `paper` fill or a bright tube. Use `motionkit/neon.py` (`line`, `tube_text`, `halo`) for hero signs.
