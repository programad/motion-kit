# Rules for agents in this repo

This repo draws motion-graphics videos in code. Read `docs/RULES.md` before you write a film.

## How to work
- A film is one Python file (see `examples/blank/film.py`). Engine: `motionkit/`. Never put a hex code or a font
  path in a film: colours and fonts come from the film's `brand.json`.
- You cannot watch video or hear audio. Review with pictures and checks, in this order:
  1. `python <example>/cast.py out/cast.png` when you add or change a character or prop
  2. `python -m motionkit.render film.py --sheet out/strip.png --frames 1.0,1.5,2.0,2.5` for the shot you are on
  3. `python -m motionkit.render film.py --check`
  4. `python -m motionkit.render film.py --sheet out/sheet.png` for the whole film
  Look at every picture you render before you report. Say plainly what you could not check.
- Render only when the checks pass: `python -m motionkit.render film.py --out out/film.mp4 --max-mb 28`.
  Never pass `--no-check` for a final render, and never loosen a check to get a render through.
- Sound first: words and beats in `timing/` before any shot. Place events with `T.at('words')`, cut on
  `T.beat_near(t)`. A word that is said more than once needs `after=`.
- Every remark from the owner becomes a rule in `docs/RULES.md` or a check in code, in the same change as the fix.
- New characters and props go into the film's `cast.py`, with a line on the review sheet. Original designs only.

## Never
- Never print, log or commit an API key. Keys come from environment variables (`ELEVENLABS_API_KEY`, `FAL_KEY`).
- Never publish or upload a video. The owner watches every render first.
- Never commit `out/`.
