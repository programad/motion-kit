---
name: Claymation
status: built
good_for: children and families, food, a friendly product story, a funny how-to, a seasonal greeting
mood: warm, playful, tactile, made by hand on a tabletop
brand: styles/claymation/brand.json
preview: docs/img/style-claymation.jpg
---
A stop-motion set: every shape is modelled in plasticine, lumpy at its edge, rounded away from the lamp, matte with a broad waxy light, pressed with thumbprints and tool marks, and standing a little off a painted card on its own soft shadow. The lens is a macro: sharp in the middle, soft toward the corners, and the light breathes from frame to frame.

- **Palette**: a painted sky-blue card `bg`, cream `paper`, tomato `primary`, cobalt `secondary`, sunflower `accent`, pea green `soft`, putty `muted`, warm dark `ink`; set colours `wall`, `floor`, `wood`, `metal`, `screen`, `night`, `sky`, `glow`, `plant`. Saturated and a little chalky, like modelling clay out of the packet.
- **Line**: `"manner": "clay"`: no outline. The edge wanders (`lump` 2.2 px), turns away from a light at the upper left (`round` 0.6), and carries a soft waxy highlight; thumbprints and tool marks (`prints` 0.5) are pressed into every larger shape; a soft contact shadow lies below and to the right (`lift` 7 px). A face is smoother: smaller lumps, fewer prints. The backdrop is a painted card, mottled and lighter where the lamp falls.
- **Type**: Titan One for display (letters rolled out of plasticine with a contact shadow, edge and waxy light), Poppins SemiBold for text (both OFL).
- **Texture**: `finish`: `macro` (the frame falls softly out of focus toward its edges, `blur` 5 px over `reach` 0.45, and its light flickers by `flicker` 0.012 twelve times a second), vignette 0.2, grain 0.012.
- **People**: `look.character` draws the cast in the manner, each part pulled 0.3 toward the brand's colours, modelled, printed and lit, on a soft contact shadow.
- **Places**: any scene in `scenes/` becomes a model set; a kitchen, a classroom, a street or a stage suits it best.
- **Motion**: on twos at 12 frames a second (`hand.boil` 12): a small shape (a puppet, a prop) is touched again between frames, so its lumps move a little while the set holds still. Squash and stretch on landings; overshoot is fine.
- **Watch for**: the macro blur softens type near the edges: keep words in the middle 55% of the frame. Prints need room (a shape under 24 px gets none). `accent` on `bg` is low in contrast: set yellow type on a `paper` card or in `ink`.
