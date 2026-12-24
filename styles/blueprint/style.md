---
name: Blueprint
status: built
good_for: how it is built, architecture, plans, engineering stories, product internals
mood: technical, careful, a plan on the table
brand: styles/blueprint/brand.json
preview: docs/img/style-blueprint.jpg
---
A technical drawing: white line on blue, a fine grid, sections cross-hatched, notes in an architect's hand.

- **Palette**: one blue `bg`, white `paper` for every line, yellow `primary` for the part being talked about, a pale blue and a warm orange as seconds. Large shapes take no colour at all; only small ones are tinted.
- **Line**: `"manner": "blueprint"`. Every outline is 2.5 px in white; a shape darker than the sheet is cross-hatched like a cut section, a strongly coloured one single-hatched. `manner_opts`: `line`, `gap`.
- **Type**: Architects Daughter for display and text, Share Tech Mono for dimensions (both OFL).
- **Marks**: `motionkit/drafting.py`. `frame` (border with zones), `dimension` and `chain` (a value too wide for its gap goes over the line), `cut` (a hatched section), `leaders` (part numbers, their lines never cross), `centre_line`, `title_block`, `solid` (a turned part seen from a little above).
- **Texture**: `finish`: the lines bleed a little (`feather`), fold creases (`folds`), paper tooth (0.1), a vignette, light grain. The backdrop is a grid, heavier every fifth line.
- **Motion**: the order of a plotter: outline, then cut faces, then dimensions, then words, each with its own `k`. Dimension lines extend, then their number appears; `apart(parts, k, gap)` slides the parts of an exploded view along their axis.
- **Watch for**: there is no dark `ink` on this sheet that reads; write on `paper` plates or in `paper` and `primary`. Make the numbers agree with each other and with the scale.

![An invented humming top in three views](../../docs/img/blueprint-drawing.jpg)
![The same sheet drawing itself](../../docs/img/blueprint-growth.jpg)

`python -m motionkit.drafting out/sheet.png` draws the first picture, `--strip` the second. In black ink on old paper this is [patent-drawing](../patent-drawing/style.md).
