# Trace a film’s own picture

Only trace a picture the film has the right to use. Never trace another brand or
character. Confirm permission for this use, including derivative artwork, and
keep the rights record with the private film. A source fingerprint identifies
the input bytes. It cannot establish permission.

Use the kit’s existing Python environment with NumPy and Pycairo. Keep the PNG,
paths and proof in private film storage. The proof contains the original. Run
from the kit root with a local, static PNG.

```sh
python -m motionkit.trace films/my-film/in.png --tones 4
```

This creates `out/in.plates.json`. The tool only creates new files. Use `--out`
for a different path and `--source asset-07` for a short, non-personal rights
record ID. The JSON keeps that ID and the PNG’s SHA-256 under `SOURCE`. It
omits the source path and pixels. The shapes can still reveal the picture.

## Review before use

To make a private review pair alongside the paths, supply the film’s brand
and one colour name per tone, darkest first. Choose a new output name for
each pass. The same tone numbers work in the film.

```sh
python -m motionkit.trace films/my-film/in.png --tones 4 --source asset-07 \
  --out films/my-film/pass2.json --proof out/pass2.png --brand films/my-film/brand.json \
  --inks ink,primary,soft,paper --screen 1 --cell 8 --svg out/pass2.svg
```

View each panel at 320 px wide. The original is on the left and the branded
trace is on the right. Check the silhouette, holes, important edges, contrast
and dot density. The optional SVG is a neutral grey path proof. For final
approval inspect the actual shot at phone size in motion with its finish.
A moving hand-drawn line can open seams between adjacent tones. Check the
smallest scale and the widest movement, including screened edges.

## Draw in the film

Load once after the film’s brand. Place or animate the group using the usual
local transform. Supply `screen` in the drawing call too. The JSON stores
geometry so a film can change inks and dot spacing without tracing again.

```python
from pathlib import Path
from motionkit import core as C, trace

plates = trace.load(Path(__file__).with_name("pass2.json"))  # keep beside the private film

def draw_detail(ctx, x, y, width):
    """Draw the approved plate group at the given top-left corner."""
    with C.at(ctx, x, y, scale=width / plates.width):
        plates.draw(ctx, ("ink", "primary", "soft", "paper"), screen=1, cell=8)
```

The example reads the private JSON written by the second command. Each tone
gets one compound path through `look.block`. The usual flat, opaque style
combines edge coverage on a transparent layer to keep seams closed during
motion. It draws any screened tone first. Outlines, shadows and custom
manners use the normal light-to-dark order. Shadows default off to avoid
shading a neighbouring plate. Use `shadow=True` or `outline=False` when appropriate. A screened
middle tone uses the next lighter ink behind dots of the next darker ink.
The dots are clipped to the exact plate and move with it. The brand can
distort a painted edge independently of that clip.

## How the grid works

- `--size` caps the longest side at 512 by default, up to 1024. No upscaling.
  Larger inputs use whole-pixel box averages of premultiplied channels and
  coverage. Crop first if a small detail needs more of the grid.
- `--alpha` cuts cells below 128 of 255 by default. Surviving cells are solid.
  Gaussian blur weights the remaining light by coverage and keeps the cut
  fixed. `--blur` is sigma in grid cells, default 1.5. Use 0 for sharp edges.
- `--tones` takes 2 to 16. Weighted RGB luma rounds to a byte and falls into
  equal bins, starting at 0 for the darkest. Empty bins keep their index.
  Closed integer loops follow cell edges. Holes wind backwards. Diagonal
  islands stay separate. Exactness applies to this quantised grid.
- `--screen` selects an interior index for previews. Omit it for solid fills.
  `--cell` sets the spacing in grid units, from 2 to 128.
- Input limits are 32 MiB, 8192 px per side and 16,777,216 pixels. A trace
  may have up to 200,000 directed unit edges before collinear points merge.
  Reduce the size or increase blur if a noisy input exceeds that budget.

Run the synthetic checks with `python -m unittest discover tests -p test_trace.py`.
