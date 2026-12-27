---
name: Coloured pencil
status: recipe
good_for: nature journals, diagrams, illustrated explainers, small inventions
mood: patient, tactile, sketched outdoors
brand: styles/coloured-pencil/brand.json
---
Single-direction coloured strokes catch on warm paper. A second pass fills the spaces on the lower right. The edge uses a darker shade of the same pencil.

Use this folder’s [brand](brand.json) for the whole look. It uses the kit fonts. For a fixed palette, change only the drawing manner between `pencil`, `crayon` and `wash`. The existing [crayon](../crayon/style.md) and [watercolour](../watercolour/style.md) brands each keep their own colours and finishing passes.

- **Pressure** increases toward the lower right. In the manner options, `shade` ranges from 0 to 1. Setting it to zero keeps just the first pass.
- **Direction** holds through a move. The default angle is −0.85 radians. The default gap is 8 pixels at 1080p. Keep the gap at least 2 pixels.
- **Detail** fades in from 6 to 36 pixels across the narrow side. Paper and ink stay solid. Transparent fills keep their original alpha. Set `line` to zero for a borderless edge.
- **Reuse** comes from a single 192 by 192 alpha tile. Each shape places it around its own centre. A camera push magnifies the same strokes.

Review the texture on a phone before choosing it for a film. The paper finish can make narrow hatching difficult to see. This recipe still needs an approved sample sheet and a first film.
