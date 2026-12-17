---
name: Cut-Paper Diorama
status: built
good_for: nature, tactile explainers, theatre
mood: layered card, warm edges
brand: styles/paper-diorama/brand.json
preview: examples/river-post/stills/paper-diorama.jpg
example: examples/river-post/film.py
---
Use `craftlooks.paper_layer(ctx, path, color, gap=...)` to give each cut-out its own fiber grain, lip and lifted shadow. The path callback builds the contour; add stable irregular points at tears and set `torn=True` for a light core. Use `holes=True` with compound paths for screen-lit shadow puppets. Move whole layers, not the seed.

See [River Post](../../examples/river-post/README.md) for a runnable demo and reference frames. Built means implemented; it does not claim an approved film.
