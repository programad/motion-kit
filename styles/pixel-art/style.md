---
name: Pixel art
status: built
good_for: game launches, retro jokes, chiptune songs, achievement and level-up moments
mood: playful, 16-bit, a cartridge you blew on
brand: styles/pixel-art/brand.json
preview: docs/img/style-pixel-art.jpg
example: examples/river-post/film.py
---
The whole film on a 480 by 270 screen of big square pixels: a fixed palette, a dark one-pixel outline, dithering where a gradient would be.

- **Palette**: 20 named colours on a deep indigo page; the finish adds three darker steps and one lighter step of each and snaps every pixel to the nearest. Add a colour to `brand.json` and it joins the palette.
- **Line**: the kit's default manner with `outline: 4` (one screen pixel) and `radius: 0`. No shadow.
- **Type**: Press Start 2P for display, Silkscreen for text (both OFL). Keep text at 36 px and up (9 screen pixels) and prefer capitals.
- **Texture**: `finish`: `pixelate` with `cell: 4` (use 6 for a chunkier 320 by 180), `colors: "brand"`, a light ordered dither (0.14). No grain, no glow.
- **Motion**: draw on twos or threes (`ON = 2`), move in whole steps (`core.on_steps`), cut rather than ease; a blink or a two-frame cycle is enough life.
- **Watch for**: thin lines and small type break up; soft glows turn into dither bands, which is the look, but keep them away from faces.

For a strict 320×180 canvas instead of downsampling a large drawing, use
`craftlooks.native_layer(ctx, draw)` (hard Cairo edges and nearest-neighbor upscale).
`dialog_box` reveals type and blinks a continue marker; `lcd_frame` offers exactly four
greens with an optional explicitly supplied previous frame, so random-access renders
are deterministic. Keep the count test on the raw finished frames; lossy MP4 is not
palette-exact. See [River Post](../../examples/river-post/README.md).
