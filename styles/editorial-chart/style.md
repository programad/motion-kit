---
name: Editorial Data Graphics
status: built
good_for: explainers and rigorous comparisons
mood: editorial, measured, tactile
brand: styles/editorial-chart/brand.json
preview: docs/img/style-editorial-chart.jpg
example: examples/river-post/film.py
---
Use `craftlooks.editorial_chart` for sourced comparisons with directly labeled endpoints and `craftlooks.pictogram_rows` for unit symbols. Pass actual observations and explicitly name illustrative data as such. The sampled series scale comes from the data; do not fabricate values in labels.

- **Labels**: `editorial_chart` writes each name at the end of its line. Names that would touch move apart, as little as they can and in the order of the lines. It returns where everything stands.
- **Callouts**: `annotate(ctx, point, text, offset, color, clear_of=made)`, with `made` the thing the chart returned. The offset is a wish: when a line, a label, another callout or the edge is in the way, the nearest clear place is taken. With no clear place it stops with an error, so shorten the words.
- **Numbers**: printed whole and with their thousands parted, from the data only.
- **Motion**: the greys are there first, the highlight line draws on last (`k`), and a callout comes in after the line has reached it.
- **Watch for**: more than about eight lines. Ask for a taller box (34 px a label) or drop the lines the story does not need.

![A page of made-up data with every piece on it](../../docs/img/editorial-chart-labels.jpg)

See [River Post](../../examples/river-post/README.md) for a runnable demo and [its frames](../../examples/river-post/stills/editorial-chart.jpg); the sample sheet shows the brand on the shapes every style is shown with, and `python -m motionkit.craftlooks out/news.png` draws the page above. Built means implemented; it does not claim an approved film.
