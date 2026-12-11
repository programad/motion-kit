---
name: Comic panel
status: recipe   # ready when its first film is approved
good_for: music videos with a story, a chain of disasters, a reveal, anything that reads like a strip
mood: loud, funny, punchy, paper and ink
---
A comic book: paper pages, panels with slanted gutters, Ben-Day dots and screentone, thick ink round everything,
sound-effect lettering that lands, word balloons, focus and speed lines.

- **Tokens**: `brand.json` in this folder: yellow `bg`, ink `ink`, newsprint `paper`, red `primary`, blue
  `secondary`, yellow `accent`, plus `night`, `sky`, `screen`, `alarm`, `ok`, `money`, `metal`, `wood`, `skin`,
  `plant`, `wall`. Fonts (OFL, licence files beside them): Bangers `display` (lettering, captions, labels), Comic
  Neue Bold `text` (balloons, code, small print). `outline: 5`, `shadow: [0, 0]`.
- **Manner**: `motionkit/comic.py`: `comic.layout` + `comic.panel` (panels that slide in, never pop), `comic.dots`
  and `comic.shade` (Ben-Day dots, screentone), `comic.focus_lines` and `comic.speed_lines` (boiling), `comic.sfx`
  (POW lettering that lands letter by letter, with a burst), `comic.balloon` + `comic.say`, `comic.caption`,
  `comic.page`, `comic.brush`, and `comic.inked` (an ink outline round any flat drawing, the figure rig included).
- **Lyrics**: `lyrics.Block(style='band', band='paper', fill='ink', accent_fill='primary')`: lines read as caption
  strips.
- **Places**: `scenes/browser-devtools`, `scenes/social-feed`, `scenes/map` (flat or a globe), `scenes/sky-space`,
  `scenes/late-night-desk`; comic pages between them.
- **Props**: `widgets.receipt` and `widgets.receipt_strip` (a bill that prints and grows along any path),
  `widgets.key`, `widgets.padlock`, `widgets.credit_card`, `widgets.stamp`, `widgets.lens` (a magnifier that
  redraws what is under it bigger), `widgets.ticker`.
- **Seams and camera**: `transitions.page` (a page turn), `Camera.swing` with `fx.tilt` in `post()` (the page swings
  in 3-D on a hit).
- **Finish**: `fx.paper` (fibres), light grain, a soft vignette.
- **Watch for**: `comic.inked` costs about 0.2 s a figure at 1080p; a crowd of figures inked every frame is slow.
  A stamp in the colour of the panel behind it disappears: stamp in ink or in a contrasting colour. Numbers in
  pt-BR: set `widgets.SEP = '.'`.
- **Motion**: panels slide in on beats, lettering lands on the word, the camera punches and shakes on hits;
  the page swing is for one or two hits a film.
