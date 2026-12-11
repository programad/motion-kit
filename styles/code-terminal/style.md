---
name: Code terminal
status: built
good_for: developer tools, release notes, error stories, songs about code
mood: nerdy, dry, glowing in a dark room
brand: styles/code-terminal/brand.json
preview: docs/img/style-code-terminal.jpg
---
A text screen in a dark room: phosphor green on near-black, amber for what matters, red for what broke, every shape a line box and every word in a fixed-width face.

- **Palette**: near-black green `bg`, phosphor green `primary`, teal `secondary`, amber `accent`, red only as `alarm`. Never more than three hues in a shot; green carries nine tenths of the picture.
- **Line**: `"manner": "terminal"`. A shape is a 2.5 px line in its own colour with a faint tint inside; boxes get a second, inner rule (a double-line frame); small things (a pill, a bar) keep most of their colour so type on them reads; a card in `paper` is inverse video. Corners are nearly square (`radius: 4`). No shadow.
- **Type**: VT323 for display (a block cursor blinks after a big title), IBM Plex Mono for text and data (both OFL, in `fonts/`). Keep text at 30 px and up: the scanlines eat thin strokes.
- **Texture**: `finish`: glow on the bright strokes, rolling scanlines (0.14), a strong vignette, light grain. The backdrop is rows of dim dashes, old output scrolling up slowly.
- **Motion**: type appears a character at a time, boxes draw corner to corner, things cut in on the beat; nothing bounces or overshoots.
- **Watch for**: dark props vanish on the dark page (they get the muted line); faces read only on small, coloured heads.
