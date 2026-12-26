Read [AGENTS.md](AGENTS.md) first for shared main, file claims and handoff rules.

# Rules for agents in this repo

This repo draws motion-graphics videos in code. Read `docs/RULES.md` (correct) and `docs/CRAFT.md` (alive: story,
scene variety, effects) before you write a film.

## How to work
- A film is one Python file (see `examples/blank/film.py`). Engine: `motionkit/`. Never put a hex code or a font
  path in a film: colours and fonts come from the film's `brand.json`.
- You cannot watch video or hear audio. Review with pictures and checks, in this order:
  1. `python <example>/cast.py out/cast.png` when you add or change a character or prop
  2. `python -m motionkit.render film.py --sheet out/strip.png --frames 1.0,1.5,2.0,2.5` for the shot you are on
  3. `python -m motionkit.render film.py --check`
  4. `python -m motionkit.render film.py --sheet out/sheet.png` for the whole film
  Look at every picture you render before you report. Say plainly what you could not check.
- Creativity is checked too: the storyboard is `storyboard.csv` and passes `python -m motionkit.storyboard`, the film
  passes `python -m motionkit.pace`, and a reviewer that did not write the film scores the storyboard and the
  contact sheet (`docs/REVIEW.md`, a sub-agent with the Agent tool) before the person sees either.
- Preview first, in the browser: `python -m motionkit.live film.py` serves the film live at http://localhost:8765/
  (ready in seconds; frames drawn on demand, the whole sound in sync, the fades; a save reloads it). The person reviews
  and approves the film there; give them the link. Only for someone away from that computer (a phone),
  `python -m motionkit.preview film.py` writes a small MP4 to send. The master is rendered once, after approval.
- When you change the engine (`motionkit/`, `tools/`), run its tests: `python -m unittest discover tests` (seconds). A
  bug you fix there gets a test that fails without the fix.
- Render only when the checks pass: `python -m motionkit.render film.py --out out/film.mp4 --max-mb 28`.
  Never pass `--no-check` for a final render, and never loosen a check to get a render through.
- Sound first: words and beats in `timing/` before any shot. Beats come from `python -m motionkit.beats`; read
  its fit line, and never cut on a plain BPM grid. Place events with `T.at('words')`, cut on `T.beat_near(t)`,
  change scenes on `T.bar_near(t)`. A word that is said more than once needs `after=`.
- Every remark from the owner becomes a rule in `docs/RULES.md` or a check in code, in the same change as the fix.
- The kit grows with every film. Before you draw anything, search it: `python -m motionkit.catalog <words>`.
  After a film is approved, move what another film could use out of the film into `cast.py` or `motionkit/`,
  each with a one-line docstring (`python -m motionkit.catalog --missing` must list nothing), and check that the
  film's contact sheet is unchanged.
- The look is the whole style, not only colours and fonts: `brand.json` (tokens), the drawing manner (how shapes
  are drawn: `"manner"` in the brand, `motionkit/manners.py`), the finish over the frame (`"finish"` in the brand,
  `motionkit/finish.py` and `fx.py`, applied in `post()` with `finish.apply`). A new look adds to these; films keep
  calling `look.*`.
- New characters and props go into the film's `cast.py`, with a line on the review sheet. Original designs only.
- A video made in many versions is a template: its fields in `template.json`, its versions rendered only with
  `python -m motionkit.batch`, after a contact sheet of the extremes (`docs/RULES.md`, Templates).

## The guided skill and the styles
- `.claude/skills/make-video/SKILL.md` is the guided path (`/make-video` here, `/motionkit:make-video` as a
  plugin). Keep it in step with the README and with the kit's commands: a change to one is checked in the other.
- Every look is a folder in `styles/` (`python -m motionkit.styles`). A new look gets a folder; a style is `built` when its brand, manner, finish and sample sheet
  (`python -m motionkit.styles --sheet`) are in the repo, and `ready` when its first film is approved.
- Every place is a folder in `scenes/` (`python -m motionkit.scenes`). A place a film draws that another film could
  use moves there; a recipe scene becomes `status: ready` when it is built and `python -m motionkit.scenes --check`
  passes. A scene writes no words and draws only with `look.*`, brand colour names and `scenes.tone()`.

## Git
- Work on `main` only. Never create or push another branch, and never ask anyone to push one.
- Every commit carries a no-reply identity, never a person's name or email. In a new clone, before the first
  commit: `git config user.name Claude && git config user.email noreply@anthropic.com && git config core.hooksPath .githooks`
  (the hook stops a commit with a personal address).
- Before every push: `python3 tools/check_history.py` must say clean. After a change to `motionkit/`, `styles/` or
  `scenes/`, run `python tools/check_all.py` too: it is every check of the kit in one command (`--quick` for the ones
  that take seconds).
- A file that exists only on someone's computer reaches this clone without a commit from that computer (a shared
  folder, an upload), and is committed here. If there is no such way, ask first.

## Docs
- A reader learns what they need (tools, accounts, keys, cost, licence limits) before the first step that needs
  it. Every prompt in the README works with no voice or music service; a paid or keyed service is an add-on
  block pasted under it.
- Every prompt is a fenced block, so it has a copy button.
- Every example film plays in the README: a web copy under 10 MB (H.264, `+faststart`), uploaded to GitHub as an
  attachment of this repo (drag it into any comment box on github.com and do not post), and its bare
  `https://github.com/user-attachments/assets/...` link on a line of its own. Video files never go into git.

## Never
- Never print, log or commit an API key. Keys come from environment variables (`ELEVENLABS_API_KEY`, `FAL_KEY`).
- Never publish or upload a video. The owner watches every render first.
- Never commit `out/`.

## Agent log
Read `AGENT_LOG.md` before you start (newest entry first) and add a dated entry at the top when you stop: who you are (tool and model), what you did, where things stand, what comes next. Full rule in `AGENTS.md`.
