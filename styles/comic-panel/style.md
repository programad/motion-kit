---
name: Comic panel
status: built
good_for: music videos with a story, a chain of disasters, a reveal, anything that reads like a strip
mood: loud, funny, punchy, paper and ink
brand: styles/comic-panel/brand.json
preview: docs/img/style-comic-panel.jpg
---
A comic book: flat colours in a heavy ink line that presses harder on the side away from the light, Ben-Day dots where a shape turns into shadow, cover lettering with a hard drop and a paper knock-out, and the whole page printed cheaply, its colour plates a little off the black.

- **Palette**: yellow `bg`, ink `ink`, newsprint `paper`, red `primary`, blue `secondary`, yellow `accent`, pink `soft`, plus `night`, `sky`, `screen`, `alarm`, `ok`, `money`, `metal`, `wood`, `skin`, `plant`, `wall`. Flat process colours: every fill is one of them, its shade is dots, never a gradient.
- **Line**: `"manner": "comic"`: the brand's heavy outline (`outline: 5`, bold), drawn a second time `weight` 0.6 of its width toward the lower right outside the shape, so every line swells on its shadow side. `dots` 0.55 (the Ben-Day shade, from nothing at the middle of a shape to its lower-right corner, in a darker tone of the fill) on a grid `cell` 11 px apart. A face keeps a few fine dots along its far edge only. The backdrop is a page of big dots that swell from the top left to the lower right.
- **Type**: Bangers for display and lettering, Comic Neue Bold for balloons and text (both OFL). A title is the colour in a heavy ink outline over an ink drop to the lower right, in a paper knock-out border, leaning forward.
- **Texture**: `finish`: `offset_print` (the black plate stays where it was drawn, the colours land 3 px right and 2 px down, so a sliver of paper shows beside each line; the paper ages a little), paper 0.07, a soft vignette, grain 0.012.
- **Manner module**: `motionkit/comic.py` for a whole page: `comic.layout` + `comic.panel` (panels that slide in, never pop), `comic.dots` and `comic.shade` (Ben-Day dots, screentone), `comic.focus_lines` and `comic.speed_lines` (boiling), `comic.sfx` (lettering that lands letter by letter, with a burst), `comic.balloon` + `comic.say`, `comic.caption`, `comic.page`, `comic.brush`, `comic.inked` (an ink outline round any flat drawing).
- **People**: `look.character` draws the cast in the manner: each part flat in its colour (pulled 0.4 toward the brand's), inked, dotted on its far side.
- **Lyrics**: `lyrics.Block(style='band', band='paper', fill='ink', accent_fill='primary')`: lines read as caption strips.
- **Places**: `scenes/browser-devtools`, `scenes/social-feed`, `scenes/map`, `scenes/sky-space`, `scenes/late-night-desk`; comic pages between them. Props: `widgets.receipt`, `widgets.stamp`, `widgets.lens`, `widgets.ticker`.
- **Motion**: panels slide in on beats, lettering lands on the word, the camera punches and shakes on hits (`transitions.page` for a page turn, `Camera.swing` with `fx.tilt` for a page that swings on a hit, once or twice a film).
- **Watch for**: a shape in `accent` on the yellow page shows only by its line; dots need room (a shape under 24 px gets none). A stamp in the colour of the panel behind it disappears: stamp in ink. `comic.inked` costs about 0.2 s a figure at 1080p.
