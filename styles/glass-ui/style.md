---
name: Frosted Glass UI
status: built
good_for: product demos, dashboards, overlays
mood: cool, translucent, layered
brand: styles/glass-ui/brand.json
preview: examples/river-post/stills/glass-ui.jpg
example: examples/river-post/film.py
---
Use `craftlooks.glass_panel(ctx, (x,y,w,h), radius, blur, tint)` on the finished base of an image-backed shot before drawing its labels. It samples a padded device-space crop, blurs at half resolution, and clips only the true rounded panel. Overlapping calls deliberately read what has already been painted. Use the separate existing glass backdrop for colored lighting.

See [River Post](../../examples/river-post/README.md) for a runnable demo and reference frames. Built means implemented; it does not claim an approved film.
