---
name: Memphis pop
status: built
good_for: launches, sales, youth brands, upbeat songs, anything that should feel like a party
mood: loud, 1980s design school, cheerful
brand: styles/memphis-pop/brand.json
preview: docs/img/style-memphis-pop.jpg
---
Bright flat colours with a thick black outline and a hard black shadow, on a page scattered with squiggles, zigzags, dots and triangles.

- **Palette**: pink `primary`, teal `secondary`, yellow `accent`, violet `soft` on cream, with black. Use them all at once; the black line holds them together.
- **Line**: the kit's default drawing with `outline: 5` (`bold_outline`) and a hard offset shadow `[9, 9]`: like the sticker style, this look is built around its shadow. `"manner": "memphis"` adds the drifting backdrop.
- **Type**: Righteous for display, Poppins SemiBold for text (both OFL). Titles are outlined and shadowed too.
- **Texture**: none, light grain.
- **Motion**: pop, bounce and overshoot (`out_back`, `core.squash`); the backdrop shapes spin; cuts on every bar.
- **Watch for**: the backdrop is busy: keep it behind cards, not behind lyrics (pass `pattern='none'` to `look.backdrop` in a lyric shot).
