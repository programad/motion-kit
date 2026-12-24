---
name: Cut-Paper Diorama
status: built
good_for: nature, tactile explainers, theatre
mood: layered card, warm edges
brand: styles/paper-diorama/brand.json
preview: docs/img/style-paper-diorama.jpg
example: examples/river-post/film.py
---
Use `craftlooks.paper_layer(ctx, path, color, gap=...)` to give each cut-out its own fiber grain, lip and lifted shadow. The path callback builds the contour; add stable irregular points at tears and set `torn=True` for a light core. Use `holes=True` with compound paths for screen-lit shadow puppets. Move whole layers, not the seed.

- **Folds**: `papercraft.hinge(ctx, draw, a, b, angle)` folds a drawing on the line from a to b and darkens it as it turns out of the light; `papercraft.rise(k)` is the angle of a pop-up piece as its page opens. Give every piece its own fold and start them one after another, back to front.
- **Puppet**: `papercraft.puppet(ctx, x, y, h, pose)` is a figure of straight pieces pinned at the shoulders, elbows, hip and knees. `walk(u)`, `wave(u)` and `bow(k)` are its poses, or name the angles yourself (`papercraft.REST` has them). Move a walking one `stride(h)` px a cycle and its feet do not slide. It returns its joints, so a thing can be put in its hand.
- **Shadow theatre**: `papercraft.lit_cloth(ctx)`, then the same puppet with `one='ink'` and `rods=`: one colour, holes cut for the light, held on rods.
- **Motion**: in held poses (`ON = 2`), one joint at a time. Card does not bend, stretch or squash.
- **Depth**: slide the layers with `depth.layer`; pass `turn=` to `paper_layer` when you rotate a card, so its shadow still falls down the picture.
- **Watch for**: a dark card on the dark page. Its lit edge is all that shows, so keep the figure in `primary`, `accent` and `paper`.

![A page that opens piece by piece](../../docs/img/papercraft-popup.jpg)
![The puppet standing, stepping, waving and bowing](../../docs/img/papercraft-puppet.jpg)
![Two puppets in one colour before a lit cloth](../../docs/img/papercraft-theatre.jpg)

See [River Post](../../examples/river-post/README.md) for a runnable demo and [its frames](../../examples/river-post/stills/paper-diorama.jpg); the sample sheet shows the brand on the shapes every style is shown with, and `python -m motionkit.papercraft out/paper.png` draws the three pictures above. Built means implemented; it does not claim an approved film.
