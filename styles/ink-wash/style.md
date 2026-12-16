---
name: Ink wash
status: built
good_for: reflective pieces, poetry, founders' letters, a quiet ending
mood: still, spare, a brush and one red seal
brand: styles/ink-wash/brand.json
preview: docs/img/style-ink-wash.jpg
---
Black ink thinned with water on warm paper: grey washes that pool dark at their edges and bleed past them, and one red mark.

- **Palette**: greys by lightness (they are dilutions of one ink) and a single seal red (`accent`), used once per shot.
- **Line**: `"manner": "wash"` with ink numbers (`thin` 0.3, `pool` 0.7, `bleed` 10, no pencil line) and a loose, still edge (wobble 2.6, no boil).
- **Type**: Crimson Text Bold for display and text (OFL).
- **Texture**: `finish`: paper tooth, a vignette, light grain.
- **Motion**: washes spread from a point (`core.grow_from`), slow dissolves, long holds; leave space empty.
- **Watch for**: people drawn with `look.character` are washed halfway toward the brand's greys and its seal red, faces in a skin wash of their own; a bare `figure.person` keeps its own colours, so recolour it (`palette=`) or draw it through `look.character`.
