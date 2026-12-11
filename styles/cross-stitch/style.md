---
name: Cross-stitch
status: built
good_for: home and craft, family stories, holiday greetings, a proverb or a motto, folk songs
mood: handmade, patient, a sampler on the wall
brand: styles/cross-stitch/brand.json
preview: docs/img/style-cross-stitch.jpg
---
Everything is sewn: one X of thread per square of linen, in a small box of thread colours, with the cloth showing where nothing is sewn.

- **Palette**: the brand colours are the threads (red, blue, gold, rose, green, brown); the page is bare linen. The finish maps every pixel to the nearest thread.
- **Line**: the default drawing, no outline; the finish `stitch` (`cell` 14: 137 by 77 stitches) makes the crosses and the weave.
- **Type**: Silkscreen (OFL), a pixel face, so letters land on the stitch grid. Keep text large: a letter needs 7 stitches of height.
- **Texture**: the stitches and the cloth; no grain.
- **Motion**: stepped: move things a whole stitch at a time (`core.on_steps`) and let rows fill in like sewing. Smooth motion makes the stitches crawl.
- **Watch for**: gradients and soft shadows turn into noise: flat fills only. Thin lines under one stitch vanish.
