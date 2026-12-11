---
name: Editorial line
status: built
good_for: essays, magazine-style explainers, product philosophy, portfolios, calm brand films
mood: refined, airy, a magazine illustration
brand: styles/editorial-line/brand.json
preview: docs/img/style-editorial-line.jpg
---
Thin even ink outlines on warm white with nothing filled in, except one vermilion accent and solid black.

- **Palette**: ink, page, and one accent (`primary` and `accent` are the same vermilion). Whatever is filled with the accent is the subject of the shot.
- **Line**: `"manner": "outline"`: every shape is an outline 3.2 px wide, closed and even; dark fills become solid ink.
- **Type**: Playfair Display SC Bold for titles, Poppins Medium for text (both OFL). Generous margins, left-aligned.
- **Texture**: none: clean page, grain 0.008.
- **Motion**: lines draw themselves in (`Path.trace`), the accent fill floods in last; calm eases.
- **Watch for**: overlapping outlines tangle: keep scenes sparse and let shapes sit side by side.
