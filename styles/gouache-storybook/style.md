---
name: Gouache storybook
status: built
good_for: children's stories, fables, family and seasonal films, gentle brand stories, a narrated memory
mood: warm, painted, a mid-century picture book
brand: styles/gouache-storybook/brand.json
preview: docs/img/style-gouache-storybook.jpg
---
Opaque paint laid with a flat brush: every fill shows its strokes, a second, darker tone is painted down the far side, and each stroke runs dry at its end, where the ground shows through the bristle marks. No outlines.

- **Palette**: a deep teal ground `bg` with cream `paper` and type, coral `primary`, pale aqua `secondary`, mustard `accent`, blush `soft`; sage `wall`, terracotta `floor`. Dusty, opaque colours, a few of them, as from a small box of tubes.
- **Line**: `"manner": "gouache"`: no outline; shapes are told apart by value. `streak` 0.5 (the brush marks in a fill: level, or upright in a tall shape), `tone` 0.5 (the darker tone on the lower left, with a ragged dry-brushed edge), `dry` 20 px (how far the paint stops short, along about a third of the bristles, at the right end of a level stroke or the top of an upright one). Display type is painted in two tones with bristle gaps. The backdrop is a ground laid in level bands.
- **Type**: DM Serif Display for display, DM Sans Bold for text (both OFL).
- **Texture**: `finish`: `bristle` 0.5 (fine level streaks and pigment grain over the whole frame, still, so flat-coloured people sit in the same paint), paper 0.06, grain 0.015. Nothing boils; a film that wants painted frames that breathe can set `hand.boil` to 4.
- **Motion**: gentle and on twos: things drift, bob and settle; a scene can be painted in (wipe each shape along its stroke). Slow pans across a wide picture.
- **People**: People drawn with `look.character` are painted: clothes in the manner's opaque strokes, faces and hands in a skin of their own (one opaque coat, a gentle second tone down the far side, no dry ends and no streaks across the eyes).
- **Watch for**: a card and a wall of nearly the same value merge, since nothing has an outline: keep `paper` away from pale walls (this brand's `wall` is sage for that reason). The dry end eats up to 20 px of a shape's right edge: keep words that far in on small pills.
