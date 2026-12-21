---
name: make-video
description: Make a motion-graphics video drawn in code (a promo, an ad, an explainer or a music video), from the idea to a rendered 1080p file, with Motion Kit. Guides the person through every choice (kind of video, subject, visual style, voice and music) with options and a recommendation, checks for any account or key before the step that needs it, then storyboards, builds, checks, iterates on quick previews and renders the master once the preview is approved. Use when someone wants to make a video with this kit, or asks how to start.
---

# Make a video

You take a person from an idea to a finished video made with this kit. They may be new to all of it. Lead them
one decision at a time; do the work between decisions yourself.

**How to ask.** Every choice is 2 to 4 options with one marked "(recommended)" and a one-line reason, plus room
for their own answer. Use the AskUserQuestion tool when you have it; otherwise number the options in plain text.
Never ask what you can find out yourself (check the folder, the tools, the keys). Ask open questions only for
what only they know (the subject, the script, the brand).

**Keep a brief.** From step 2 on, write every decision into `films/<slug>/brief.md` (kind, length, format,
subject, audience, message, tone, style, sound, words). Read it back at the start of each step, so the work can
stop and resume in a later session.

**Any agent.** This file works in any coding agent (Claude Code, Codex, others) and as a pasted brief in a chat
assistant. Where it says "a reviewer", use a sub-agent if your tool can start one, else a new session
(`docs/REVIEW.md`, "Who reviews").

**Honesty.** You cannot watch video or hear audio. You review with still frames, contact sheets and the kit's
checks, and you say what you could not check. A person reviews the film on quick previews and watches the
final render, which is made only after they approve a preview.

## 0. The kit and the tools (no questions unless something is missing)

1. Find the kit: a folder with `motionkit/` and `CLAUDE.md`. If the current folder is not one, ask where to
   put it, recommending a new folder here, and run
   `git clone --depth 1 https://github.com/programad/motion-kit`. Work inside it from then on.
2. Read `CLAUDE.md` and `docs/RULES.md`. They are the rules of every film.
3. Check: `python3 --version` (3.10 or newer) and `ffmpeg -version`. If ffmpeg or cairo is missing, give the one
   command for their system (README, Quick start) and wait for them to run it.
4. The Python packages live in the kit's own `.venv`. If that folder is missing, offer to make it (recommended):
   `python3 -m venv .venv`, then `.venv/bin/python -m pip install -r requirements.txt`. Check it with
   `.venv/bin/python -c "import cairo, numpy, fontTools, shapely"`.
   Where this file says `python`, run `.venv/bin/python`: turning the environment on in one command does not always
   last until your next one. In a command you give the person, start with `source .venv/bin/activate`.
5. Prove it works: `python -m motionkit.render examples/blank/film.py --check`. If that fails,
   `python tools/check_all.py --quick` says which part is broken.

## 1. The kind of video

Ask what they are making. Recommend from what they already said (a product: promo; teaching: explainer; a
song or lyrics: music video).

| Kind | Typical length | Usual sound |
|---|---|---|
| Promo or ad | 30 to 60 s | voice-over with a music bed, or on-screen text |
| Explainer | 1 to 2 min | voice-over |
| Music video | the song, 2 to 3 min | a song, lyrics as moving type |
| A template, made in many versions | 10 to 30 s | music or sound effects; a spoken line per version is an add-on |
| Something else | ask | ask |

If they want the same video for many people, customers or events (each with its own name, numbers, colour or
logo), it is a template: follow "When it is a template" below alongside the steps.

Then the length (offer the typical one first), and the format: landscape 1920x1080 (recommended: every example
is laid out for it) or vertical 1080x1920 for phones (the film is laid out for it from its first shot, and every
command runs with `MK_SIZE=1080x1920`).

## 2. Subject, audience, message, tone

Ask in one go, in their words: what it is about, who will watch it, the one thing a viewer should remember,
and what they should do after (the call to action, if any). Then the tone: funny, warm, serious or hype,
recommending the one that fits the subject and audience.

Read `docs/CRAFT.md`, section 1, first. Offer 3 concepts in one line each (the hook of the first second, the
turn, the ending), each naming its **running object** and its **payoff**, and recommend one. A funny one lands each
joke on its word. Create `films/<slug>/` by copying `examples/blank/`, and start the brief.

## 3. The visual style

Run `python -m motionkit.styles` and offer the styles that fit, 3 or 4 at most:

- a **ready** style: show its preview picture (the `preview` path in its `style.md`) and its example film;
- a **built** style: show its sample sheet (the `preview` path); the kit draws it today, and this would be its
  first film. Copy its `brand.json` and `fonts/`, and give the film `def post(fr, t): return finish.apply(fr, t)`
  (`from motionkit import finish`) so the style's finish lies over every frame;
- a **recipe** style: say plainly that the first film in it builds its drawing manner and finish, so it takes
  longer, and that the style is ready for every film after;
- **their own**: they describe it, or give reference pictures or a brand guide.

Recommend by fit with the tone and the subject. Then:

- Ready style: copy its `brand.json` (and the fonts it names) into the film folder. Shapes are flat or have a light
  line unless the style is sticker (heavy borders only there, with `"bold_outline": true`). Flat is the default:
  set `"shadow": [0, 0]` unless the person picks the offset-shadow finish of sticker or midnight-pop, and put
  lyrics as outlined lettering (`style='outline'`: no plate, so they never hide the animation; a strip, `style='band'`, only over a flat empty background). Ask for their brand colours
  and fonts only if the video is for a brand; put them in `brand.json`, never in the film.
- Recipe or their own: draw 3 style frames (1920x1080 PNG, the same scene: a title, a character, a card with
  text), show them side by side, let them pick and adjust. Build the look in its three layers (tokens in
  `brand.json`, the drawing manner in a look module, the finish in `post()` with `motionkit/fx.py`). Anything
  new goes into `motionkit/` with a one-line description. When the film is approved, the style folder gets
  `status: ready`, its brand file, the film as its example and a preview (`styles/README.md`, "Add a style").

## 4. Voice and music

First find out what is available, and never print a key:

```bash
[ -n "$ELEVENLABS_API_KEY" ] && echo "ElevenLabs key: set" || echo "ElevenLabs key: not set"
[ -n "$FAL_KEY" ] && echo "fal.ai key: set" || echo "fal.ai key: not set"
```

and look in your own tool list for an ElevenLabs or a Suno connector. Then offer, each labelled **ready** or
**needs** what is missing:

| Sound | Needs |
|---|---|
| No voice: the story in on-screen text, with the kit's sound effects | nothing |
| A quiet music bed made by the kit (`BED = dict(mood='cozy')`: cozy, warm, bright, dreamy), alone or under a voice | nothing |
| Their own music file | a file they have the rights to |
| Their own voice | a recording; word timings come from Whisper, free, on their computer |
| AI voice-over | the ElevenLabs connector, or `ELEVENLABS_API_KEY`, or `FAL_KEY` |
| AI song | a Suno account (its connector for Claude, or the app) |

Recommend: promo, an AI voice-over if one is ready, else on-screen text; explainer, a voice; music video, a song.
A film with no song gets the kit's music bed, so no demo is silent.
If they pick something that is not ready, say exactly what to do (`docs/AUDIO.md`, README "What you need"),
and offer to go on with a ready option meanwhile. If the video is for commercial use, say once that free
ElevenLabs and Suno plans do not allow it.

## 5. The words

Write them with them, as a draft they edit:

- voice-over: a script of about 2.3 words a second of film, short sentences, a joke landing on its last word;
- song: lyrics with a chorus that comes back, and the genre, mood and tempo for the music tool. Write them to the
  five-line plot of `docs/CRAFT.md`: every verse makes the running object bigger, at least one number or object
  per line that a picture can show, and the last line is the payoff;
- no voice: the on-screen lines, few words each, timed by you.

Show the draft, take their changes, and save it in the brief. Do not generate audio before they approve it.

## 6. Sound and timings

Follow `docs/AUDIO.md`. Make or bring the audio into `films/<slug>/audio/`, and write `timing/words.json` (the
time of every word) and, for any music, `timing/beats.json` with `python -m motionkit.beats`. Read its fit line:
if it warns, try `--bpm` or the music tool's own beat map. With a drum stem, add `--stem drums.wav` (beats from
the stem, bars from the mix) and read both fit lines. Check the words against the script or lyrics line by line
and tell them which lines you are unsure of. With no sound at all, there are no beats: place things by
reading time, and skip this step.

## 7. Places, cast and props

First the places. Read the words (or lyrics) and `scenes/README.md`, "Which scene for which moment", and run
`python -m motionkit.scenes` (add a word to filter). Offer 3 to 5 scenes for the film, one marked as the **home
scene** (the place the chorus or the main point comes back to), each with the sections or beats it carries and
how its dial rises over the film; recommend the set. A ready scene: render its sheet in the film's brand
(`python -m motionkit.scenes --sheet out/scenes.png --brand films/<slug>/brand.json --only <names>`, with
`MK_SIZE=1080x1920` for a vertical film), look at it, show it. A recipe scene: say that the film builds it, so it
takes longer, and that it is ready for every film after. A place of their own: write its `scene.md` first.
Write the chosen scenes into the brief.

Then the cast. Search before drawing: `python -m motionkit.catalog <words>` for each character, prop and screen. Reuse what
exists; people are drawn with `motionkit.figure.person` (builds, poses, a walk, 23 eased expressions, hairstyles, outfits (`outfit=`, a suit included), a sash of office (`sash=`), period hats (`hat=`) and a high collar (`collar='high'`), facial hair (`facial=`), a mixed cast, lip sync with `figure.talk` and `speech.mouth_at` (`speech.lipsync(words, lang='pt')` for Portuguese; `by='sound'` when espeak-ng is there), a breath, blinks and looks with `t=`, changes of pose with `figure.act_at(style, [(0, 'stand'), (1.2, 'wave')], t)`, `rim='auto'` on dark scenes: `python -m motionkit.figure out/figures.png` shows them all and checks them), never by hand.
A mascot that sings, talks or must feel alive (a kids' song, a brand character) is drawn first: a `motionkit.drawn.Art` (a hundred or more hand-placed shapes on a layer tree, keyed outlines for the mouth and the blink; start from `examples/mascot-lab/capi.py`). For a stand-in or a turntable there is `motionkit.puppet.Puppet` (a design dict posed in 3D and drawn flat: every angle from `turn`, walk and run cycles, hands and feet by IK, a tail and ears that trail; `rig.States` cross-fades poses and feelings) with its mouth driven by `motionkit.lips` (espeak-ng phonemes for English or Portuguese, loudness, optional Rhubarb); start from `examples/mascot-lab` and `docs/MASCOT-RIG.md`.
For a cast (a kids' story, an educational song, several animals, children or vehicles), do not draw each one: follow `.claude/skills/make-mascot/SKILL.md` (`motionkit.presets` builds a mascot from a spec, `motionkit.character` makes any of them act, talk and travel).
Draw what is missing in the film's `cast.py` with a review sheet (original designs only, one size per
character, a menu of named expressions). Render the sheet, look at it yourself, then show it and take remarks.

## 8. The storyboard

Read `docs/CRAFT.md` (and, before your first film, `docs/craft-example.md`). Write the five-line plot, the cast with
their wants, the running object and the payoff into the brief. Then the storyboard, no code yet, as
`films/<slug>/storyboard.csv` (the columns are in `examples/blank/storyboard.csv` and `motionkit/storyboard.py`):
one row per shot, about one per sung or spoken line, start and end on beats (scene changes on bar lines), the words,
the place and framing, the cast, the main colour, the verb, the prop that acts the line, the running object's size,
the hits, the seam into the shot, where the lyric sits, and the ideas you dropped. Shot 1 is the hook, already
moving.

1. **Ideas round**: for every line, three pictures; keep the one that acts it, list the other two in `ideas`.
2. **Check**: `python -m motionkit.storyboard films/<slug>/storyboard.csv` until it says 0 findings. Change the
   storyboard, never the limits; a row that breaks a rule on purpose says why in `allow`.
3. **Review**: a reviewer that did not write it gets the words and the storyboard only, with the brief in
   `docs/REVIEW.md`. Save the answer in `films/<slug>/review.md`. Below 22 of 30 or any score under 3, fix the
   weakest shots and review again (at most three rounds). Put its kit gaps in `films/<slug>/kit-notes.md`.

Show the person the storyboard with the review's score and what you changed because of it, and get a yes before
building.

## 9. Build

Shot by shot: draw it, with the world moving behind whatever rests (`motionkit.amb`), depth layers where there is
a place (`motionkit.depth`), and the acting calls for every big move (`core.anticipate`, `squash`, `follow`,
`motion_blur`); `examples/kit-tour` shows each. Render a strip of frames across it
(`python -m motionkit.render films/<slug>/film.py --sheet out/strip.png --frames ...`), look at the strip
yourself, fix what you see, then the next shot. Write what each shot must do in `EXPECT` (`expect.visible`,
`before`, `moves`, `still`, `in_frame`, `at`, `gone`; `python -m motionkit.expect films/<slug>/film.py` lists the
tags). Then `--check` (it judges `EXPECT`, and fails a stretch over 1.5 s where nothing
moves; a hold that is meant goes in `HOLDS` with a reason), then
`python -m motionkit.storyboard films/<slug>/storyboard.csv --film films/<slug>/film.py` (the film still matches
its storyboard), then `python -m motionkit.pace films/<slug>/film.py` (where nothing lands for 5 s: add a hit with
a reason, or list it in `QUIET`), then the whole contact sheet. Anything you had to draw by hand that the kit should
have had goes in `kit-notes.md` as you go.

**Second review**: the reviewer gets the words, the contact sheet, the seam sheet and the pace report
(`docs/REVIEW.md`), same bar. Fix what it finds, especially every consistency finding. Then show the person the
sheet with the score, as short, wide pictures (add `--parts` to `--sheet`): nobody can read one tall picture in a chat.

Between places, design the seams: a change of scene sits on a bar line and gets a transition that belongs to the
story (`motionkit/transitions.py`: brush, iris, whip, push, mist, flash, leak, wind, match, paint, page, dissolve, wipe, panels, slide, blinds, clock, tiles,
dots, doors, spin, glitch),
listed in `SEAMS = {cut: tr.iris(...)}`. A plain cut is for action or a deliberate smash cut. Look at
`--seams out/seams.png` (five frames across every seam) before the render.

**Physical sense, before every preview (required).** `python -m motionkit.sense films/<slug>/film.py`. It draws
three moments of every shot at full size and crops, at 100 %, every hand, held thing, screen and thing on a desk;
it adds the kit's own staging checks (a screen faces the eyes and is within reach, the hands reach the keys, the
desk top is under the forearms, things stand on the top and not inside each other, layer order, grips that wrap
from outside the outline). The first run writes `sense.md` beside the film: answer the six questions of every shot
(use, support, hold, order, camera, motion) from the crops, `- yes: ...`, `- n/a: ...` or `- fixed: ...`, and run it
again until it says every shot makes sense. A person at a computer, a desk, a laptop, a phone or anything held is
drawn with `motionkit.workdesk` (one camera for the person and the props), never with flat props placed by hand.

## 10. Preview, then render and deliver

**Preview first, live in the browser.** Once the sheets look right and `motionkit.sense` passes, start the live preview on the computer where
the person watches: `python -m motionkit.live films/<slug>/film.py` (http://localhost:8765/). It plays within
seconds, nothing rendered: frames are drawn on demand at half size, the whole soundtrack is the clock (sync holds),
and the film's `FADES` are there. Give the person the link, say which shots changed and what you could not check,
and ask for numbered remarks (step 11). Fix them in the film files: the page reloads by itself at the same moment,
so tell them it is ready to watch again. Only if they cannot open the page (they are away from that computer, on a
phone), make a quick MP4 of the same thing, `python -m motionkit.preview films/<slug>/film.py` (a minute or two),
and send the file itself. A preview is never the delivery. Do not render the master until they approve the film in
the preview.

**Before any preview**, `python -m motionkit.forensics --draw films/<slug>/film.py --strip out/found.png` finds what
appears, vanishes or jumps in one frame, straight from the code, in a minute or two. Fix each one; list only what is
meant.

**Then the master, once.** Before the render, go through `docs/CRAFT.md`, section 6, at full size. Then
`python -m motionkit.render films/<slug>/film.py --out out/<slug>.mp4 --max-mb 28`, only when every check
passes. After the render the forensics check the file itself (pops, jumps, frozen stretches, dips, and the sound
within 20 ms of the song); a finding stops the delivery until it is fixed, and
`python -m motionkit.forensics out/<slug>.mp4 --film films/<slug>/film.py --strip out/found.png` shows each one. The file opens from black over 0.5 s and closes to black over 1.5 s, picture and sound, on its own; `FADES = (in, out)` in the film changes the lengths (`FADES = None` for a loop that must start and end on a full picture). Give them both files (the master and the small copy), say what you could not check, and ask them to
watch it at normal speed, on a phone. Their remarks on the master go back through a preview before the next
render.

## 11. Their remarks, and the kit grows

Ask for remarks, numbered, on the preview (step 10). For each: fix it in the film, show it on a new preview, and turn it into a rule in `docs/RULES.md` or a check
in code. A remark that a reviewer could have caught also goes into the brief in `docs/REVIEW.md`, and one that a
storyboard could have shown goes into `motionkit/storyboard.py`. When they approve the film, harvest it: move every drawing, motion and effect another film could use
into the kit, and every place into `scenes/` (a recipe scene it built becomes `status: ready`), each with a
one-line description (`python -m motionkit.catalog --missing` lists nothing), check the
contact sheet is unchanged, update the style's folder, and list what the kit gained. Then go through
`kit-notes.md`: what you moved into the kit, and for each gap too big for this film, a proposal (an issue on the
kit's repository in neutral words, or a note for the person). Tell the person both lists.

## When it is a template

One film, many versions: `examples/thank-you/` is the model (its `film.py`, `template.json`, `customers.csv`,
`extremes.csv`), and `motionkit/template.py` documents the format.

1. **Fields** (with step 2): list with them every value that changes from version to version, and where the
   data lives (a CSV export of a spreadsheet, or a JSON list; you can write it with them). Write
   `films/<slug>/template.json`: a kind, a default and a limit for each field. The limits come from the layout:
   the longest text must still fit, the smallest and largest number must still look right.
2. **Film** (with step 9): read the values with `V = template.load()` and `template.apply_brand(V)` right after
   the brand is loaded. Text on a colour that comes from the data takes `S.on('<colour name>')` (ink or paper,
   whichever reads), a logo on that colour sits on a paper tile, and anything sized by a count is capped so one
   looks as good as many. With no data the film renders its defaults, like any film.
3. **Extremes** (before their data): write `extremes.csv` with the longest and shortest value of every field,
   the darkest and the lightest colour, and no logo. Run
   `python -m motionkit.batch films/<slug>/film.py films/<slug>/extremes.csv --sheet out/extremes.png --frames ...`
   and look at every picture; fix the film until both rows look right.
4. **Their data**: `python -m motionkit.batch films/<slug>/film.py <data> --sheet out/versions.png --frames ...`.
   A row that breaks a limit stops the batch with the row and the field; tell them which rows to fix, or ask
   whether to raise a limit (and then test the new extreme). Show the sheet.
5. **Render** (step 10): tell them the time first (rows times the time of one version), then
   `python -m motionkit.batch films/<slug>/film.py <data> --out out/<slug> --max-mb 28`. Each version is
   named from the template's `file_name` field.
6. **A spoken line per version** (only with a voice service, step 4): one clip per row in one voice, saved as
   `films/<slug>/voice/<file name>.mp3`, its path in a `voice` column, and an `audio` field with `max_s`. Say
   that it costs one clip per row before you make them.

## Never

- Never print, log or commit a key. Keys live in environment variables.
- Never publish or upload the video. They watch it first and decide.
- Never use another company's mascot, logo or characters.
