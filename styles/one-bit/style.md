---
name: One bit
status: built
good_for: nostalgia, computing history, a deliberately lo-fi joke, e-paper products
mood: an early desktop computer, crisp and tiny
brand: styles/one-bit/brand.json
preview: docs/img/style-one-bit.jpg
---
Two colours and nothing between: black and white pixels, every grey made by an ordered dither pattern.

- **Palette**: tokens are greys picked by lightness; each lands on its own dither pattern (about eight distinct steps). `ink` and `paper` name the two printed colours, so a sepia or a green-screen version is two hex codes away.
- **Line**: the default manner with a 3 px outline (one screen pixel), small corners. No shadow.
- **Type**: Silkscreen for display and text, VT323 as the mono (both OFL). Keep text at 30 px and up.
- **Texture**: `finish`: `one_bit` (`cell` 3: a 640 by 360 screen; `contrast`). No grain: noise would flicker in the dither.
- **Motion**: steps, not eases (`core.on_steps`), cuts, and wipes made of blocks; draw on twos or threes.
- **Watch for**: soft gradients and glows turn into dither ramps; a dithered grey behind small type hurts it, so put words on pure `paper` or pure `ink`.
