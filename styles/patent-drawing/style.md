---
name: Patent Drawing
status: built
good_for: inventions, how a thing works, a mock-serious product story
mood: precise, old, proud of its invention
brand: styles/patent-drawing/brand.json
preview: docs/img/style-patent-drawing.jpg
---
Black ink from a ruling pen on old paper: numbered parts, a heavier line on the shadow side, tone made of ruled lines and dots.

- **Palette**: one ink on a cream sheet. The brand's other colours are only steps of tone; no colour ever appears.
- **Line**: `"manner": "patent"`. Every line is heavier low on the right. A tone is parallel lines, closer when it is darker and crossed when it is dark; a small dark shape is solid ink. Skin is a thin even wash. `manner_opts`: `line`, `gap`.
- **Marks**: `motionkit/drafting.py`. `solid(ctx, x, y, s, profile)` draws a turned part (a knob, a wheel, a bowl) from its half outline, with ruled lines that follow its shape; `leaders` numbers the parts and never crosses two lines; `stipple` shades with dots; `outline(heavy=1)` is the shade line on any shape.
- **Type**: Old Standard, Bold and Regular (OFL). `FIG. 1` under a figure, and even part numbers (10, 12, 14), the same number for the same part in every figure.
- **Texture**: `finish`: ink that has crept a little into the paper (`feather`), fold creases (`folds`), a faint tooth, a vignette.
- **Motion**: outline first, then shading, then numbers. An exploded view pulls the parts along their axis (`apart(parts, k, gap)`).
- **Watch for**: a large dark area turns grey and busy, so keep the page light and the figure in the middle. Invent the thing: never copy a real patent, its number or its signatures.

![An invented humming top, pulled apart and whole](../../docs/img/patent-drawing.jpg)

`python -m motionkit.drafting out/sheet.png --patent` draws the picture. Its blue sister is [blueprint](../blueprint/style.md). Built means the kit draws it today; no film in it has been approved yet.
