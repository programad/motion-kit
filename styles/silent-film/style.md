---
name: Silent film
status: built
good_for: slapstick, a story told with title cards, origin stories, a mock-historical joke, flashbacks
mood: 1910s, flickering, theatrical, warm
brand: styles/silent-film/brand.json
preview: docs/img/style-silent-film.jpg
---
A worn sepia print: the light flickers, the frame weaves in the gate, scratches run down it and dust flashes by, inside a heavy vignette.

- **Palette**: sepia only: the finish maps every colour between dark brown and cream, so design in light and dark.
- **Line**: the default drawing with a thin dark outline.
- **Type**: Cinzel Decorative Bold for title cards, Old Standard for text (both OFL). Words go on their own card between shots, white on dark, as an intertitle.
- **Texture**: `duotone` to sepia, `old_film` (flicker, weave, scratches, dust at 16 pictures a second), a strong vignette, grain 0.09.
- **Motion**: act it big: wide gestures, fast walks, irises in and out (`transitions.iris`). Hold title cards long enough to read twice.
- **Watch for**: the flicker is strong on a phone at full brightness: lower `flicker` under long text.
