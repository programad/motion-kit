---
name: Airbrushed chrome
status: built
good_for: cars and motor culture, arcade and pinball nostalgia, rock and synth music, a product hero shot, a loud title
mood: glossy, showy, a showroom at night
brand: styles/airbrush-chrome/brand.json
preview: docs/img/style-airbrush-chrome.jpg
---
Every shape is polished metal in its own colour: a sky running down to a bright horizon, the dark ground under it, a bevel of light, a star where the lamp hits; all of it on a graphite studio sweep, sprayed soft with an airbrush.

- **Palette**: graphite `bg`, pearl `paper`, and candy colours that become tinted chrome: red `primary`, electric blue `secondary`, gold `accent`, violet `soft`, steel `muted`. `glow` is the warm light the ground throws back into the lower half of a mirror.
- **Line**: `"manner": "chrome"`. A shape over 84 px is a mirror (`shine` 0.85: a sky, a wavy horizon at about half its height, the ground below); a pill, a bar or a card is a soft tube of light instead, so words on it read; walls and floors are only sprayed from dark to light. Every shape has a bevel (`rim` 2.2 px: light upper left, dark lower right) and a thin dark edge (`line` 1.6), and shapes over 120 px carry a star of light that twinkles (`glint` 1). Display type is chrome lettering with a dark edge and a star on its first letter.
- **Type**: Russo One for display, Poppins SemiBold for text (both OFL).
- **Texture**: `finish`: `airbrush` (`bloom` 0.4: light spreads from bright shapes into the dark beside them, never into a light card, so type stays sharp; `mist` 0.5: a fine still spatter), vignette 0.3, grain 0.012.
- **Motion**: slow, heavy moves and long holds; a glint that travels along a title (`fx.streak` on a hit); things slide in on the floor's reflection. Not a style for fast cutting.
- **Watch for**: the horizon crosses the middle of every large shape, so a face drawn on a disc has it between eyes and mouth; give faces a `paper` or small disc if that bothers. Many mid-size shapes mean many stars: set `glint` 0 for busy scenes. People keep their flat colours and look matt beside the metal.
