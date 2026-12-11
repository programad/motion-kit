# Styles

Every look the kit can make, one folder each. The `make-video` skill offers them; `python -m motionkit.styles`
lists them. A style is **ready** when the kit can draw it today, and a **recipe** when it is written down but the
first film in it still has to build its drawing manner and finish (that film takes longer, and leaves the style
ready for the next one).

| Style | Status | Good for |
|---|---|---|
| [sticker](sticker/style.md) | ready | product promos, friendly explainers, app screens |
| [midnight-pop](midnight-pop/style.md) | ready | songs, bold statements, startup and internet humour |
| [lit-cartoon](lit-cartoon/style.md) | ready | stories with characters and places, music videos |
| [flat-vector](flat-vector/style.md) | ready | explainers, onboarding, story music videos (flat, no shadow) |
| [synthwave-80s](synthwave-80s/style.md) | recipe | music, retro launches, anything that wants neon |
| [future-interface](future-interface/style.md) | recipe | tech products, data, AI, dashboards |
| [vintage-print](vintage-print/style.md) | recipe | heritage brands, history, food, crafts |
| [soft-3d](soft-3d/style.md) | recipe | toys, kids, playful consumer products |
| [comic-panel](comic-panel/style.md) | recipe | music videos with a story, a chain of disasters, a reveal |

## Add a style

1. Describe it in words, and gather what defines it: a palette, two open-licence fonts, the way shapes are drawn
   (outline, shading, light), what lies over the frame (grain, glow, scanlines, halftone), how things move.
2. Draw 3 style frames of the same scene (a title, a character, a card with text) and pick one.
3. Build it in the kit's three layers: tokens in a `brand.json`, the drawing manner in a look module, the finish
   in `post()` with `motionkit/fx.py`. Anything new goes into `motionkit/` with a one-line description.
4. Write `styles/<name>/style.md` (copy a ready one) with `status: ready`, its brand file, an example film and a
   preview picture, and add its row above.

A recipe becomes ready the same way: the first film made in it finishes steps 2 to 4.
