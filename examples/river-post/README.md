# River Post: five looks in one dispatch
One courier in a red scarf, one parcel, a closed road, and a ferry to get it across. This 18-second source demo uses fictional route data and a generated-in-code sound bed. It is a kit exercise, not an approved film or a release to the demo site.

| Issue | Moment | Reusable piece | Frames |
| --- | --- | --- | --- |
| [#8](https://github.com/programad/motion-kit/issues/8) | 0–4 s | Native 320×180 canvas, parallax, stepped sprite and RPG dialogue; handheld uses four greens, a pixel grid and deterministic ghosting. | [Pixel / LCD strip](stills/pixel-art.jpg) |
| [#10](https://github.com/programad/motion-kit/issues/10) | 4–8 s | Padded, half-resolution backdrop blur within rounded panels, plus tint, rim, diagonal sheen, fine frost and cast shadow. | [Glass strip](stills/glass-ui.jpg) |
| [#12](https://github.com/programad/motion-kit/issues/12) | 8–12 s | Sourced line/bar helpers, direct labels, cue leader and partially clipped pictograms; only the line and pictograms appear in this film. The bar path runs in the tests. | [Editorial strip](stills/editorial-chart.jpg) |
| [#13](https://github.com/programad/motion-kit/issues/13) | 12–16 s | Seeded paper fibers, irregular cut paths, lit edges, layered shadows, and an even-odd puppet cutout around the lighthouse beam. | [Diorama strip](stills/paper-diorama.jpg) |
| [#17](https://github.com/programad/motion-kit/issues/17) | 16–18 s | One `Camera.project_on_hit(t, ry=..., rx=..., dur=...)` opt-in; end-to-end renderer applies the homography after the film finish. A computed cover crop avoids blank or mirrored edges. Give edge content enough safe margin. | [Swing strip](stills/perspective-swing.jpg) |

Generate the video and verify the kit from the repo root (Python with `requirements.txt`, Cairo and FFmpeg):

```sh
python -m motionkit.storyboard examples/river-post/storyboard.csv
python -m unittest discover -s examples/river-post -p check.py
python -m motionkit.render examples/river-post/film.py --check
python -m motionkit.render examples/river-post/film.py --out out/river-post.mp4 --scale .5
python -m motionkit.styles --check
python -m motionkit.catalog --missing
```

Review the handheld palette from lossless renderer frames, not H.264 screenshots: chroma subsampling changes individual RGB values. Use a previous raw frame from the same shot when calling `lcd_frame`, so seeking and parallel renders agree. `glass_panel` needs an image-backed Cairo context to sample a backdrop; the bounds-only recording pass traces the same shape without pixels. The perspective cover crop uses nearest sampling for CPU speed; use modest angles around type and avoid overlapping hits.

The still strips are contact-sheet samples from the same source. The music and imagery are generated locally from code; no outside assets were added. No watch-through or outside approval is implied.
