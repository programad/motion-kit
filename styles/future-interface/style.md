---
name: Future interface
status: built
good_for: tech products, data, AI, dashboards
mood: precise, calm, high-tech
brand: styles/future-interface/brand.json
preview: docs/img/style-future-interface.jpg
---
Thin lines, few fills, HUD brackets around what matters, numbers that count up, a mono font.

- **Palette**: near-black navy `bg`, cyan `primary`, blue `secondary`, mint `soft`, amber `accent` for the one thing to look at, red only as `alarm`.
- **Line**: `"manner": "hud"`. A shape is a 2 px line in its own colour with a faint tint inside; boxes get corner brackets just outside them; small things keep most of their colour; a `paper` card is a lit panel. `manner_opts`: `line`, `tint`, `brackets`.
- **Type**: Rajdhani for display and text, Share Tech Mono for data (both OFL). Titles are plain and widely spaced.
- **Texture**: `finish`: glow, very light scanlines (0.05), a vignette. The backdrop is a grid of fine dots with a cross every fourth, drifting.
- **Motion**: fast in, exact stop (`out_cubic`), nothing overshoots; values count up with `widgets.ticker`; `fx.glitch_slices` on a cut.
- **Watch for**: dark props get the muted line; give a dark object a bright edge when it matters.
