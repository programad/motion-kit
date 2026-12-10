---
name: 80s synthwave
status: recipe   # ready when its first film is approved
good_for: music, retro launches, anything that wants neon
mood: nostalgic, cool, night drive
---
Neon on near-black, a sunset striped with horizontal cuts, a grid floor running to the horizon, chrome lettering.

- **Tokens**: `brand.json` in this folder: near-black blue `bg`, magenta `primary`, cyan `secondary`, yellow
  `accent`, a `sunset`, `chrome` and `glow`. Fonts (OFL, licence files beside them): Russo One `display` (lyrics,
  labels), Audiowide `title`, Monoton `neon`, Mr Dafoe `script`. `outline: 0`, `shadow: [0, 0]`.
- **Manner**: `motionkit/neon.py`: `neon.line` (a bright core over a wide soft stroke of the same colour),
  `neon.tube_text`, `neon.chrome` (title type in a gradient with a hard horizon line), `neon.halo`,
  `neon.scan_reveal` (words written in by a moving scan edge). Fonts fall back to `display` when a brand lacks a
  role, so the manner works with any brand.
- **Places**: `scenes/night-drive` (the grid floor scrolling to a striped sun, city, palms; `end` makes the road
  end in a void), `scenes/car-dashboard` (gauge, centre screen, radio, glove box), `scenes/car-seats` (driver and
  passenger seen from the hood). The three share one car, so a film can cut between them.
- **Props**: `widgets.steering_wheel` (three spokes, grips, a neon arc; `from_back=True` for a camera on the hood),
  `widgets.speedometer` (its unit plate flips or jams between two units; the needle presses on its end
  stop; the glass cracks), `widgets.modal`, `widgets.post_it`, `widgets.ticket`, `widgets.search_box`.
- **Finish**: `fx.glow` and `fx.scanlines`, light grain.
- **Watch for**: Russo One and DM Sans have no check mark or Greek letters; the glyph check now reports any
  character a font cannot draw. Neon on near-black hides dark props: give a dark object a neon edge.
- **Motion**: slow, smooth (`inout`); the grid and the sun carry the beat, not the type.
