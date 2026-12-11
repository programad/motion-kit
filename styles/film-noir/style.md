---
name: Film noir
status: built
good_for: mysteries, post-mortems, confessions, a serious telling of a silly story
mood: night, rain, one detail in red
brand: styles/film-noir/brand.json
preview: docs/img/style-film-noir.jpg
---
Black and white with heavy grain and dark corners, and one colour that survives: whatever is drawn in the `primary` red stays red.

- **Palette**: greys from near-black to bone white, chosen by lightness, and one red. Use the red for one thing per shot (the clue, the error, the button).
- **Line**: the default flat manner, no outline, no shadow; shapes separate by tone, so neighbours must differ in lightness.
- **Type**: Bebas Neue for display, Courier Prime Bold for text (both OFL): a title card and a typewriter.
- **Texture**: `finish`: `duotone` from `ink` to `paper` with `keep: primary` (`reach` sets how near to the red counts), a strong vignette (0.45), grain 0.05.
- **Motion**: slow pushes, hard cuts, a light that sweeps (`amb.rays`), blinds or rain over the frame.
- **Watch for**: anything orange or pink is near enough to the red to keep some colour (default shirts do): recolour the cast, or lower `reach`.
