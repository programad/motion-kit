---
name: 80s synthwave
status: built
good_for: music, retro launches, night drives, anything that wants neon
mood: nostalgic, cool, a night drive at the end of the world
brand: styles/synthwave-80s/brand.json
preview: docs/img/style-synthwave-80s.jpg
---
Neon on near-black: a night sky with a striped sun on the horizon and a neon mountain range, a glowing perspective grid floor that runs toward the camera, every shape sinking toward the night at its foot under a thin neon edge, chrome titles.

- **Palette**: near-black blue `bg`, magenta `primary`, cyan `secondary`, yellow `accent`, violet `soft`, a `sunset`, `chrome` and `glow`, and a deep indigo `floor`: the colour the grid is laid on, kept apart from `bg`, `night` and `screen` (at least 0.03 away) so nothing else catches the grid.
- **Line**: `"manner": "synth"`: a fill runs from its colour at the top to `fade` 0.45 of the way to `night` at its foot, under a neon tube `tube` 2.6 px of a lighter tone (cyan where the colour would sink). A shape in `floor` stays flat for the grid. Skin is lit cyan from one side and magenta from the other, with no tube. The backdrop is the whole night: sky, stars, the striped sun (`sun` 250 px) and mountains on the `horizon` (0.6 of the height), and the floor below it.
- **Type**: Audiowide `title` (big titles in chrome: `neon.chrome`, a cold sky over a hard horizon line over a warm ground, a magenta edge), Russo One `display` (smaller type as a lit tube), Rajdhani SemiBold `text` (cards and captions), Monoton `neon`, Mr Dafoe `script` (all OFL).
- **Texture**: `finish`: `grid_floor` (`fx.grid_floor`: glowing lines on every pixel of the `floor` colour below the horizon, rows sliding toward the camera half a row a second, so whatever stands on the floor hides the grid and a room's own floor becomes the grid), `glow` 0.45, `scanlines` 0.08, grain 0.018.
- **Manner module**: `motionkit/neon.py` for a whole shot: `neon.line`, `neon.tube_text`, `neon.chrome`, `neon.halo`, `neon.sky`, `neon.sun`, `neon.mountains`, `neon.grid` (a drawn grid with an end, for a void), `neon.road`, `neon.palm`, `neon.scan_reveal`.
- **People**: `look.character` draws the cast in the manner, each part pulled 0.45 toward the brand's colours with its neon edge, and a soft contact shadow on the grid.
- **Places**: `scenes/night-drive` (the road on the grid to the striped sun), `scenes/car-dashboard`, `scenes/car-seats` (one car, so a film can cut between them). Props: `widgets.steering_wheel`, `widgets.speedometer`.
- **Motion**: slow and smooth (`inout`); the grid and the sun carry the beat, not the type. The grid loops every 2 s (`speed` 0.5).
- **Watch for**: dark props vanish on near-black: give a dark object a neon edge (the manner does, unless the edge would sink too). A flat area in exactly the `floor` colour above the horizon gets no grid. Russo One has no check mark or Greek letters.
