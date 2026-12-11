---
name: Glitch
status: built
good_for: outage and bug stories, cyber security, electronic music, hacker humour, a system failing
mood: unstable, electric, something is wrong with the signal
brand: styles/glitch/brand.json
preview: docs/img/style-glitch.jpg
---
Clean neon shapes on near-black whose signal keeps breaking: bands slide sideways and colours part for a few frames, again and again.

- **Palette**: cyan `primary`, hot pink `secondary`, acid yellow `accent`, violet `soft` on near-black.
- **Line**: the default drawing with a thin outline 2 in the shape's own family; flat fills.
- **Type**: Russo One for display, Space Mono Bold for text (both OFL).
- **Texture**: `glitch` (a burst of 0.18 s about once a second, a faint fringe between), scanlines, a little glow.
- **Motion**: cut on the bursts: time a break to a beat with `every`, or call `fx.glitch_slices` yourself on the hit and leave the finish quiet.
- **Watch for**: a burst over a line of text makes it unreadable for its frames: keep reading text up for a second or more.
