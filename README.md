# Motion Kit

Promo videos, ads, explainers and music videos that are **drawn entirely in code**. You describe the video,
Claude writes Python that draws every frame, ffmpeg encodes it. No video-generation models and no timeline
editor: a render costs nothing, comes out the same every time, and the text is always sharp.

**[See every demo on the demo site](https://programad.github.io/motion-kit/)**: moving and still, by style and by kind of video.

Three example films, three looks, one engine. Press play to watch one; open "Every shot" for one frame per shot.

**Kerfuffle**, a promo ad: outlined stickers, hard shadows (55 s)

https://github.com/user-attachments/assets/090ec478-35ba-4c53-b48d-800bb9cfd66c

<details><summary>Every shot</summary>

![Kerfuffle contact sheet](docs/img/kerfuffle.jpg)

</details>

**One User**, a song video: no outlines, coloured offset shadows, moving lyrics (3 min)

https://github.com/user-attachments/assets/2fb34c2d-1402-4346-a98c-e3de5db4ad27

<details><summary>Every shot</summary>

![One User contact sheet](docs/img/one-user.jpg)

</details>

**There's a Goat on My Car**, a song video: shaded forms that look lit, a sky from dawn to night (2 min 20 s)

https://github.com/user-attachments/assets/ad9e5aa1-26e3-40b8-9b8a-d1070d6be4ac

<details><summary>Every shot</summary>

![Goat on My Car contact sheet](docs/img/goat-on-my-car.jpg)

</details>

## What you need

**For everything:** Claude Code with an Opus or Fable class model, Python 3.10 or newer, ffmpeg and the cairo
library. That is enough to render the three examples (their audio is in the repo) and to make new films with:

- the kit's own sound effects (synthesized, no samples, no licence),
- music you already have the rights to: the kit finds its beats in the waveform,
- your own recorded voice: [Whisper](https://github.com/openai/whisper) runs on your computer, free, and gives
  the time of every word.

**Only for an AI voice or an AI song**, one of these. Each has an add-on prompt below.

| To make | With | You need |
|---|---|---|
| a voice-over | the ElevenLabs connector in Claude | an ElevenLabs account, connected at [claude.com/connectors/elevenlabs](https://claude.com/connectors/elevenlabs) |
| a voice-over | the ElevenLabs API | an ElevenLabs key in `ELEVENLABS_API_KEY` |
| a voice-over | fal.ai | a fal.ai key in `FAL_KEY` (pay per use) |
| a song | Suno, in its app or its connector for Claude | a Suno account |

Free plans of ElevenLabs and Suno are for non-commercial use only, and ElevenLabs asks free users to credit it;
a paid plan gives commercial rights. Keys live in environment variables, never in a prompt or a committed file.
Commands for each: [docs/AUDIO.md](docs/AUDIO.md).

## Quick start

Set it up once:

```bash
# 1. The programs it needs
# macOS:          brew install python cairo pkg-config ffmpeg
# Debian/Ubuntu:  sudo apt install git python3-venv python3-dev build-essential libcairo2-dev pkg-config ffmpeg

# 2. The kit, and its Python packages in a folder of their own
git clone https://github.com/programad/motion-kit
cd motion-kit
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

# 3. Prove it works (a minute or two)
python tools/check_all.py --quick
```

In every new terminal, run `cd motion-kit` and `source .venv/bin/activate` first. Until you do, `python` may be missing or may
not find the packages.

Then try the example promo:

```bash
python -m motionkit.render examples/kerfuffle/promo.py --sheet out/sheet.png     # look first: one frame per shot
python -m motionkit.render examples/kerfuffle/promo.py --check                   # the checks alone
python -m motionkit.live examples/kerfuffle/promo.py                             # watch it live: http://localhost:8765/ (Ctrl+C stops it)
python -m motionkit.render examples/kerfuffle/promo.py --out out/promo.mp4 --max-mb 28
```

The live preview plays the film in your browser within seconds, with the whole soundtrack and the fades, nothing
rendered: Python draws each frame as the page asks for it. Review and change the film there (a save reloads it);
render the master only once the film is approved. The last line runs the checks, renders the 1920x1080 master, and writes a second copy under 28 MB. The promo
takes about three minutes on four cores; a song video about ten.

## Three ways to use it

1. [The guided skill](#the-guided-skill): Claude asks you what you want, one choice at a time, and makes the video.
2. [Make a video with this kit](#make-a-video-with-this-kit): one prompt you copy and fill in.
3. [Build your own generator from scratch](#build-your-own-generator-from-scratch): ten prompts, in any visual
   style.

To make one video in many versions (one per customer, person or event), see
[One template, many versions](#one-template-many-versions).

Every prompt below is a block with a copy button: copy it, replace the `<...>`, paste it into Claude Code. Each
route starts with a **base prompt that needs no voice or music service**. If you have one of the services above,
paste its **add-on** under the base prompt, in the same message.

How it works: [how the picture follows the music](#how-the-picture-follows-the-music),
[the kit gets better with every video](#the-kit-gets-better-with-every-video), [any visual style](#any-visual-style).

## The guided skill

`make-video` is a Claude Code skill that runs the whole workflow with you. It asks what kind of video you are
making (promo, explainer, music video, or a template made in many versions), the subject, the audience and the
tone, offers styles from [styles/](styles/README.md) with their previews and places from [scenes/](scenes/README.md)
for each part of the story, checks which voice and music services
you have before offering them, writes the script or lyrics with you, then storyboards, builds, checks and
renders. Every choice comes with options and a recommendation. Your answers are kept in the film's `brief.md`, so you can stop and resume.

Before anything is built, it writes the storyboard as a table that `python -m motionkit.storyboard` checks (a new
picture about every line, neighbours that look different, a prop and a hit in every shot, a running object that
grows, three ideas per line), and a reviewer that did not write the film scores the storyboard and later the
contact sheet ([docs/REVIEW.md](docs/REVIEW.md)). [docs/craft-example.md](docs/craft-example.md) shows the whole
path on one invented song.

**In a clone of this repo**: do the [Quick start](#quick-start) set-up, open Claude Code in the folder and type `/make-video`.

**With another agent** (Codex, a chat assistant with a shell, any coding agent): open it in a clone and say:

```text
Read AGENTS.md, then follow .claude/skills/make-video/SKILL.md step by step to make a video with me.
```

**In any folder**: type these two lines in Claude Code once to install it as a plugin, then type `/motionkit:make-video`. If
the kit is not in the folder, the skill offers to clone it and set it up.

```text
/plugin marketplace add programad/motion-kit
/plugin install motionkit@motion-kit
```

## Make a video with this kit

The base prompt:

```text
Read CLAUDE.md, docs/RULES.md, docs/CRAFT.md and docs/AUDIO.md, and run `python -m motionkit.catalog` to see what the kit can
already draw. Then make a <30 second promo | 2 minute explainer | music video> about <subject> for <audience>.
The look: <describe it, or name one of the example looks>.
The sound: <"no voice: the story is told in on-screen text, with the kit's sound effects" | "my music file
<path>, which I have the rights to" | "my own voice recording <path>: get the word timings with Whisper" |
"see the add-on below">.
Work in this order and show me each step: the sound and its timings, 3 style frames if the look is new, the cast
sheet, the storyboard as a table, then the film shot by shot. Render only when every check passes.
```

**Add-on: an AI voice-over.** Paste it under the base prompt, in the same message.

```text
Add a voice-over. The script: <...>. Make it with <the ElevenLabs connector | the ElevenLabs API, key in
$ELEVENLABS_API_KEY | fal.ai, key in $FAL_KEY>, in a <warm | dry | fast | ...> voice, and keep the time of every
word in timing/words.json. Things land on the words; if the film has music, it sits under the voice and the cuts
follow its beats.
```

**Add-on: an AI song.** Paste it under the base prompt, in the same message.

```text
The film is a song video. The song: <genre, mood, tempo>, about <...>, lyrics <...or "write them with me first">.
Make it with <the Suno connector | I will make it in the Suno app and give you the file>, on a plan that allows my
use. Get the time of every sung word from Suno's lyric alignment into timing/words.json and check it against the
lyrics line by line. The lyrics are moving type, cuts sit on beats, scene changes on bar lines.
```

Before the final render, ask for a preview and review that instead:

```text
Start the live preview (python -m motionkit.live) and give me the link. I will give remarks there; fix them and
tell me when the page shows the fix. Render the 1080p master only after I approve the film in the preview.
```

After you watch the preview (or the render):

```text
Remarks: 1) <...> 2) <...> 3) <...>
Fix each one in the film, AND put what it teaches into the kit: a rule in docs/RULES.md or a check that stops the
render, and any drawing or motion worth reusing into cast.py or motionkit/ with a one-line description. Show me
before and after frames for each fix, and list what the kit gained.
```

## One template, many versions

The same video for many people or customers, each with its own name, numbers, colour and logo, from a
spreadsheet. The film is written once; `template.json` beside it lists the values that change, each with a
default and a limit; one row of data is one version.

![Three versions of the thank-you template](docs/img/thank-you-versions.jpg)

Three versions of [examples/thank-you](examples/thank-you/), a 15 s thank-you from a made-up community platform
to its customers, one row each of `customers.csv`. The first one:

https://github.com/user-attachments/assets/4b644a79-a949-43f4-9589-8926764726e8

<details><summary>The other two versions</summary>

https://github.com/user-attachments/assets/385e85ac-4769-4aea-a3a7-471a3937ba5e

https://github.com/user-attachments/assets/9d7a0922-0d2e-4d65-b5ae-86f7083c35f3

</details>

Made with:

```bash
python -m motionkit.batch examples/thank-you/film.py examples/thank-you/customers.csv --sheet out/versions.png
python -m motionkit.batch examples/thank-you/film.py examples/thank-you/customers.csv --out out/thank-you --max-mb 28
```

The batch first checks every row against the template (a name longer than its limit, a number out of range, a
colour that is not a colour, a missing logo file, two rows with the same file name), then runs every version
through the kit's checks, and renders only when all of them pass: a bad row costs a second, not a batch. Each
version is a file named from the row (`out/thank-you/night-owl-chess-club.mp4`). Here one took about 30 s on
four cores.

Field kinds: `text` (with the most letters it may have), `int` (a range), `color` (can set a brand colour, so the
whole film takes it), `image` (a PNG, such as a logo), `audio` (a sound file, with the longest it may last) and
`choice` (one of a list). The film reads them as `V.first_name`, `V.members` (`motionkit/template.py`).

The idea is the one behind Remotion's dataset renders (props per row, one file per row) and After Effects'
data-driven templates (fields bound to a spreadsheet). What the kit adds: limits on every field, and checks on
every version before any render.

**Make a template.** The base prompt, with no voice or music service:

```text
Read CLAUDE.md and docs/RULES.md, and look at examples/thank-you (its film.py, template.json, customers.csv and
extremes.csv). Make a template: a <15 second thank-you | 30 second offer | welcome video | ...> about <subject>,
made once for each <customer | person | event> in <my file data.csv | a list you write with me>.
The values that change: <name, company, a number, their colour, their logo ...>. The look: <...>.
The sound: <the kit's sound effects | my music file <path>, which I have the rights to>.
Show me the fields with their limits, then a contact sheet of the longest and shortest values, then one sheet
with every version. Render the batch only when every version passes the checks.
```

**Add-on: a spoken line per version.** Paste it under the base prompt, in the same message. It needs a voice
service (see [What you need](#what-you-need)), and it costs one voice clip per row.

```text
Each version also says one line in its own words: "<Thank you, {first_name}!>". Make one clip per row with
<the ElevenLabs connector | the ElevenLabs API, key in $ELEVENLABS_API_KEY | fal.ai, key in $FAL_KEY>, in one
<warm | bright | ...> voice, save them as voice/<file name>.mp3, put each path in a voice column of the data, and
give the template an audio field with the longest the line may last.
```

## Build your own generator from scratch

Give these to Claude Code **one at a time**, in an empty repo. After each one, look at what it made, say what is
wrong in plain words, and move on only when it is right. You need what [What you need](#what-you-need) lists, and
an idea of the look (a few reference images help a lot). The order matters: **rules, look, engine, checks, cast, sound, storyboard,
shots, review.** Skipping ahead to "make me a video" is what produces a video you throw away.

**1. Ground rules**

```text
We are building a tool that draws motion-graphics videos entirely in code: Python draws every frame with
pycairo, ffmpeg encodes. No video-generation models, no stock footage.

Create CLAUDE.md with these standing rules:
- You cannot watch a video or hear audio. You review by rendering still frames and contact sheets and looking
  at them, and by checks in code. Say plainly what you could not check.
- Every remark I make about a video becomes a written rule in docs/RULES.md or a check that stops the render.
  Never fix a remark only in the one film.
- The kit grows with every film. Before drawing anything, search what the kit already has. After every film,
  move what could be reused (characters, props, layouts, motions, effects) out of the film into the kit, each
  with a one-line description, so the next film is faster and repeats none of the old mistakes.
- One brand file holds every colour, font and line weight. A film never contains a hex code.
- Nothing appears or disappears in a single frame. No looped motion. Frame 1 is already moving.
- API keys come from environment variables. Never print, log or commit one.
```

**2. The look, before any engine**

```text
The videos are for <who and what>. The look: <for example "80s synthwave: neon on near-black, chrome lettering,
a grid floor, glow and scanlines" | "flat vector, no outlines, geometric shapes" | "vintage print: paper texture,
three inks, halftone" | "futuristic interface: thin lines, mono type, HUD frames" | "soft 3D, like clay or
plastic, lit from the top left">. Brand colours: <hex codes, or "propose a palette">. Fonts: <names, or "pick two
open-licence fonts and download them into the repo with their licence files">.

Draw 3 different style frames (1920x1080 PNG) of the same scene: a title, a character, a card with text.
Show me all three side by side. I will pick one.
```

```text
I pick frame <n>. Change <...>. Now lock the look in three layers:
- brand.json: colours by role (bg, ink, paper, primary, secondary, accent), fonts, line weight, corner radius,
  texture amount.
- a look module: ONE function that draws any shape in this manner (fill, outline, shading, light, shadow), and
  card, pill, title, bubble and backdrop built on it. Films call these and never draw a bare fill.
- a finish: the effects laid over every whole frame (grain, glow, scanlines, halftone, vignette, whatever the
  look needs).
Redraw the style frame using only these three, and show me.
```

**3. The engine**

```text
Write the engine as a small package:
- core: easing (with a minimum ease time), text drawn from the font's own outlines so it looks the same on every
  machine, containers that fit text into a box, basic shapes.
- the film contract: a film is one Python file with DUR, SHOTS = [(start, end, draw_function)], and optional
  AUDIO, CAM (camera), post (frame effects).
- the renderer: frames go to ffmpeg in parallel chunks, audio is mixed and loudness-normalised, output is
  1920x1080 at 30 fps, with an optional second copy under a size limit.
- contact sheets: one frame per shot, or a strip of the times I give.
- a catalog command that lists every reusable function with its one-line description, and searches it.
Prove it with a 6 second test film and show me its contact sheet.
```

**4. The checks**

```text
Add checks that run before every render and stop it when one fails:
- safe area: all text, and everything that logs its box, stays inside the screen with a margin on every frame.
  Things in flight and deliberate bleeds are exempt.
- cuts: every cut is within 0.05 s of a beat, unless the film lists it with a reason.
- hook: frame 1 is a full picture, and at least a third of the screen changes in the first half second.
- dry pass: every frame draws without an error; a failure names the second it happened.
- motion: a small frame every quarter second, finished by post(), so a crash shows in seconds; and no stretch over
  1.5 s where nothing moves across the picture, unless the film lists it as a hold with a reason.
Show me each check failing on purpose, then passing.
```

**5. Cast and props**

```text
Design the cast: <mascot, characters, product screens, props>. Each character is one function with a menu of
named expressions and one fixed size. Original designs only: nothing that resembles an existing mascot or logo.
Draw one review sheet with every character, every expression and every prop. I review the sheet before any film.
```

What to expect: the examples' sheets for [Kerfuffle](docs/img/kerfuffle-cast.jpg),
[One User](docs/img/one-user-cast.jpg) and [Goat on My Car](docs/img/goat-cast.jpg).

**6. Sound first.** The base prompt:

```text
Sound comes before pictures. The sound of the first film: <"no voice: on-screen text and sound effects" | "my
music file <path>" | "my own voice recording <path>" | "see the add-on below">.
- Sound effects: a small set synthesized in code (pop, tick, whoosh, thud, ding), which a film lists as cues with
  a time and a volume. No samples.
- A voice recording: the time of every word with Whisper (word timestamps on) into timing/words.json.
- Music: find the beats in the waveform, not from the BPM alone: an onset curve (how much new sound arrives every
  few milliseconds), the tempo from its autocorrelation, then beat tracking that follows the strongest onsets at
  that tempo. Bar lines are every fourth beat, starting on the one with the most bass. Write timing/beats.json and
  print a fit score (onset strength at the beats against the average) for the map and for the same map moved
  half a beat, so we know it is on the beat without listening.
Add a helper so a film asks "when is this word said" or "where is the nearest beat" and never types a second.
```

**Add-on: an AI voice-over.** Paste it under prompt 6, in the same message.

```text
Also support AI narration. Generate it with <the ElevenLabs connector | the ElevenLabs API, key in
$ELEVENLABS_API_KEY | fal.ai, key in $FAL_KEY>, keep the time of every word, and convert it to the same
timing/words.json. A key is read from the environment, never written in a file. Test it on this script: <...>.
```

**Add-on: an AI song.** Paste it under prompt 6, in the same message.

```text
Also support songs made with Suno (its connector, or a file I download from the app on a plan that allows my
use). Convert Suno's lyric alignment to the same timing/words.json and check it against the lyrics line by line;
tell me which lines you are unsure of. Test it on: <song file and lyrics>.
```

**7. The storyboard, as a table**

```text
Write the storyboard as a table, no code yet. One row per shot: start and end (on beats, scene changes on bar
lines), the words heard, what is on screen, what moves, what lands on which word. Rules: shot 1 is the hook; one
idea per shot; a joke lands on its word; no shot repeats the layout of the shot before it. Follow docs/CRAFT.md:
first the five-line plot, the running object and the payoff, then about one shot per line (a new picture every 3
to 4 seconds), each with the prop that acts its line and an effect or hit. Write it as storyboard.csv with the
columns of examples/blank/storyboard.csv, three ideas per line, and run python -m motionkit.storyboard on it until
it passes. Then have a reviewer that did not write it score it with the brief in docs/REVIEW.md, and fix the
weakest shots before you show me.
```

For a song, add:

```text
Lyrics are moving type, not karaoke: every line is a block placed in the free part of its own shot, every word
lands on its syllable, and a check stops the film if two lines in a row sit in the same place.
```

**8. Build it shot by shot**

```text
Build shot 1 only. Search the catalog first and reuse what exists. Render a strip of 6 frames across the shot and
look at them yourself before you show me. Fix what you see: overlaps, text too small for a phone, empty areas,
anything cut off by the edge, a word that lands on the wrong moment. Then the next shot. After the last one run
every check and show me the contact sheet of the whole film.
```

**9. The review loop.** Review in the live preview (`python -m motionkit.live`: it plays in the browser in seconds,
full sound, fades), at normal speed. Render the master once the film is approved there, and watch that on your
phone. Then:

```text
Remarks: 1) <...> 2) <...> 3) <...>
For each remark: fix it in this film AND turn it into a rule in docs/RULES.md or a check in code, so it cannot
come back in the next film. Then show me before and after frames for each fix.
```

```text
The film is approved. Harvest it: move every drawing, layout, motion and effect that another film could use out
of the film into the cast file or the kit, each with a one-line description, and keep the film rendering the
same (compare the contact sheet before and after). List what the kit gained.
```

**10. The next film, or a new look**

```text
New film on the same kit: <brief>. Read docs/RULES.md and search the catalog before you plan. Reuse the cast,
props and motions. What is missing goes into the kit, not into the film.
```

```text
Same kit, new look: <describe it>. Write a new brand.json, a new drawing manner in the look module and a new
finish; add what is missing to the kit. Keep the films' calls the same, so any film can switch look by loading
another brand file. Show me the same contact sheet before and after.
```

**When it looks wrong, say it like this**

| You see | Say |
|---|---|
| it feels like slides | "Something must move in every shot from its first frame, and every cut is on a beat." |
| it feels like karaoke | "No fixed lyric plate. Each line gets its own place and its own entrance." |
| things blink in | "Nothing pops in one frame. Ease everything over at least a quarter of a second." |
| characters bob up and down | "Sway side to side, slowly. Never bounce on the beat. Props never dance." |
| sizes drift between shots | "Give every character one size in a chart and check it on the contact sheet." |
| text is cut off or tiny | "Text lives in containers that fit it, and the safe-area check runs on every frame." |
| the same mistake again | "Make it a check that stops the render." |

## How the picture follows the music

Claude cannot hear, so it measures. Before the first shot is drawn, two files exist:

- **Words** (`timing/words.json`): when each word is said or sung, from the voice tool's timestamps
  (ElevenLabs), the song tool's lyric alignment (Suno), or Whisper.
- **Beats** (`timing/beats.json`): found in the waveform by `python -m motionkit.beats song.mp3 timing`. It
  measures how much new sound arrives every 12 ms (drum hits, note starts), finds the tempo at which that curve
  repeats best, then follows the strongest hits that stay evenly spaced at that tempo. Every fourth beat, starting
  on the one with the most bass, is a bar line.

The BPM alone is not enough: it says how fast, not where. Laid as a plain grid from the first beat, the examples'
tempos drift up to a second off by the end of a song, and a cut must sit within 0.05 s. So the tool tracks every
beat, and prints a fit score (how much stronger the sound is at its beats than on average; 1 is chance, the
examples score 2.8 to 3.7). It warns when the same beats half a beat later fit better, which means the map is on
the off-beats. A BPM from your music tool still helps as a hint: `--bpm 128`. With a drum stem, `--stem drums.wav`
takes the beats from the stem's hits, keeps the bars from the mix, and prints the fit line of both.

Check the words before placing shots. This local check reads only the timing file. Set `--duration` to the
length of the finished soundtrack in seconds, including any lead-in. Omit it to check the words alone.

```sh
python -m motionkit.timing check timing/words.json --duration 90.25
```

A timing slip stops the command and prints the affected words and times. Review these locally before sharing
a log. In film code, `T.slips(duration=film_seconds)` checks the times after the track offset.

For a new alignment source, keep the original spelling and accents. Convert milliseconds to seconds if needed.
Each word holds its text, start and end. An omitted end uses the next start or the line's `end` for the last word.
The check requires a final end time so it can catch a word clipped by the end of the film.

```json
{"lines": [{"words": [["São", 0.10, 0.35], ["Paulo", 0.40, 0.92]], "end": 0.92}]}
```

Then a film asks the timings and never types a second:

```python
cut = T.beat_near(T.at('and now'))     # the beat nearest to these words: a cut
scene = T.bar_near(t)                  # the nearest bar line: a change of scene
k = C.land(t, T.at('Gary'))            # 0 -> 1, starting early so the thing ARRIVES on the word
glow = T.pulse(t)                      # 1 on every beat, fading: for the world, never a character
```

and the cut check stops the render when a cut is more than 0.05 s from a beat. Details: [docs/AUDIO.md](docs/AUDIO.md).

## The kit gets better with every video

The first film takes the longest. Every review after it leaves something in the kit, so the next film starts
further along and repeats fewer mistakes:

| From the review | Goes into | So that |
|---|---|---|
| a remark ("the title pops in") | a rule in `docs/RULES.md`, or a check in `motionkit/render.py` | it cannot come back |
| a drawing worth keeping (a character, a prop, a chart) | the cast file or `motionkit/`, with a one-line description | the next film reuses it |
| a motion or a formula that worked (an entrance, a shake, an easing) | `core.py`, `camera.py` or `fx.py` | it becomes one call |
| a look | `brand.json`, the look module, the finish | every film can wear it |

Before drawing anything, Claude searches what exists: `python -m motionkit.catalog star` lists every function
with "star" in its name or description, in the kit and in the examples' own files. `--missing` lists the ones with no
description yet, because an undocumented drawing is one the next session will not find.

Two examples from this repo. A mistyped sound cue once failed a render at the very end, after six minutes of
frames; now the sound is mixed first and a cue check stops a bad cue in seconds. The goat film needed its picture
tilted in space; `fx.tilt` and `fx.shift` were written for it, and every film has them now.

## Any visual style

The style is code, not a setting, so a look can be anything you can describe. It lives in layers:

| Layer | Where | Decides |
|---|---|---|
| tokens | `brand.json` | colours, fonts, line weight (flat by default; a heavy line needs `"bold_outline": true`), corner radius, shadow offset, grain, the hand-drawn line (`"hand"`) |
| drawing manner | `motionkit/look.py`, a named manner of `motionkit/manners.py` chosen in the brand (`"manner": "marker"`, `hud`, `terminal`, `blueprint`, `cutout`, `wash`, `crayon`, `glass`, `comic`, `synth`, `charcoal`, `clay`, ...), or a module of the film's own (the goat's `shade.py`) | how every shape is filled, outlined, shaded and lit |
| finish | the film's `post()`, built from `motionkit/fx.py`, or the brand's own list (`"finish"` in `brand.json`, applied with `finish.apply`: big pixels on a palette, chalk dust, a tube screen, two inks, an engraving) | what lies over the whole frame: grain, vignette, flashes, colour split, tilt, glow, scanlines, halftone, risograph, paper; and for a moment: zoom blur, shockwave, bulge, ripple, mosaic, focus pull, tilt shift, streaks, light leak, letterbox, spot, grade, negative |
| motion | `core.py` easing and acting, `camera.py`, `amb.py`, `depth.py` | how things arrive, wind up, squash, swing after and blur; how the camera pushes and shakes; the world that keeps moving; layers that slide at their own depth |
| cast | the film's `cast.py` | who and what appears |

The three examples share the engine and differ in tokens, manner, finish and cast. Each is a ready style in the
registry, [styles/](styles/README.md) (`python -m motionkit.styles` lists it). The registry can also hold recipes:
looks written down, whose first film builds the drawing manner and the finish. None is open now. 80s synthwave and
comic panel are built (the `synth` manner draws the night sky, the striped sun and the mountains, `fx.grid_floor`
lays a glowing grid on the floor colour; the `comic` manner inks and dots every shape, the `offset_print` finish
prints the colours off the black plate), and two new looks joined them: charcoal sketch (charcoal and white chalk on
toned paper, the `tooth` finish) and claymation (plasticine on a model set, moving on twos, the `macro` finish).
Every sample sheet draws its four people through `look.character`, so it shows how a cast looks in that style.

Built styles (the kit draws them today; each has a sample sheet in `docs/img/style-<name>.jpg` and waits for its
first film): the list is in [styles/README.md](styles/README.md), and every sheet on one page in
[docs/STYLES.md](docs/STYLES.md).

![every built style, one title frame each](docs/img/styles-built.jpg)

Glow, scanlines, halftone, a risograph print, paper and a perspective grid floor (`fx.grid_floor`) are in `fx.py` now. Pick a recipe in the guided skill, or ask with
prompt 10 ("same kit, new look"), and they join the kit for every later film. A look of your own becomes a new
folder in the registry the same way.

## Characters in the film's own look

People take the brand's manner by themselves: a `figure.person`, someone at a desk (`workdesk.draw`) or two people who
meet (`together`) come out with the linocut's knife-cut key line and combs, the marker's hatching, the neon tube, the
lead line of a pane, the torn paper's white rim (`manner=False` keeps a person flat). An animal, a mascot, a robot or a
prop is drawn by its own module in its own colours; wrap the call in `look.character` and it takes the manner too:

```python
look.character(ctx, lambda c: animals.animal(c, x, y, 220, 'dog', t=t), at=(x, y))
```

It draws the character once on a layer of its own, reads it back as flat areas of colour (skin, hair, top,
trousers, shoes), gives each an ink of the brand (only the brand's own, where the manner prints with few), traces
each area back into a shape and hands it to the manner's own `block`. `at` is the point it stands on: hatching,
grain and rough edges ride along with it, and hold still while it stands still. A colour keeps its ink in every
frame of a walk, and a face keeps its eyes readable in every brand's inks and through every finish.
`python -m motionkit.styled` checks it in every built style (the traced shape matches the drawn one, only the
brand's inks where it prints with few, no bare or stray parts, the edge stands out from the room, the texture rides
along when it moves, nothing changes between two boils of the line, no colour changes ink over a walk; each check
has a self-test) and writes the sheets below. A person costs about 100 ms at 1920x1080.

![The same three people in every built style](docs/img/people-in-styles.jpg)
![The same three people in every built style, continued](docs/img/people-in-styles-2.jpg)
![A walk in five styles, ten frames each: the treatment holds from frame to frame](docs/img/people-in-styles-motion.jpg)

## Alive, not animated

What separates a film that feels alive from shapes that slide is mostly the same few things, and each is one call.
[examples/kit-tour](examples/kit-tour/film.py) shows them one shot each:

https://github.com/user-attachments/assets/8d4f4647-60d0-4482-811b-20108cca353c

| What | Call | What it does |
|---|---|---|
| a world that keeps moving | `amb.pack(ctx, t, 'air')`, `amb.specks`, `amb.grass`, `amb.clouds` ... | dust, glints, clouds, grass, light, each on its own clock; the motion check fails a frozen stretch |
| a hand-drawn line | `"hand"` in `brand.json`, or `with core.hand():` | every outline wobbles and boils 8 to 12 times a second; the colour slips off its line; `fx.paper` under it |
| acting | `core.anticipate`, `squash`, `follow`, `stagger`, `motion_blur` | a wind-up before the move, a soft landing that keeps its volume, loose parts that swing after, a blur on fast things |
| depth | `with depth.layer(ctx, 0.2):`, `depth.blurred`, `depth.haze` | far, mid, subject and near layers slide at their own speed under the camera, hazed and out of focus |
| effects with a reason | `vfx.pop`, `vfx.dust`, `vfx.sparks`, `vfx.smoke`, `vfx.fire`, `vfx.rain`, `vfx.bolt` ... | what a hit, a landing, a fire or a storm leaves in the air: 21 drawn effects, each one call ([below](#effects-hits-fire-weather-light)) |
| a finish | `fx.glow`, `fx.scanlines`, `fx.halftone`, `fx.riso` | neon, a screen, newsprint, a three-ink print knocked off register on a hit |
| a music bed | `BED = dict(mood='cozy')` in the film | a light, low background score made in code (keys, pad, bass, brushes): every demo has one, no service, MIT; `music.grid` gives its exact beats and bars to cut on |
| beat hits you can see | `T.contact(t, hit)`, `T.ripple(t, hit, dist)` | a pose that winds up, strikes on the hit frame and rebounds; the same hit reaching the far parts of a place later |
| interface motion | `widgets.ticker`, `widgets.connector`, `core.grow_from`, `core.stagger_by`, `core.morph` | digits that roll to a new value, an arrow that stays attached to two moving things, a menu that grows from its button, a stagger by importance, one outline turning into another |
| paying | `widgets.card_machine`, `widgets.receipt(up=True)`, `receipt_strip`, `receipt_drift`, `credit_card` | a payment you can see: the machine gives back its paper slot, the receipt rises out of it, and the paper piles up on the floor |
| app screens | `widgets.form`, `settings`, `stepper`, `calendar`, `map_card`, `player`, `call_tile`, `notifications`, `search_results`, `checkout`, `skeleton`, `toggle`, `button`, `field` | the pieces of a product demo, each a card sized by one width and drawn in the brand: a sign-up form that fills field by field, a switch that slides, a button that presses and ticks, a stepper that walks, a picked day, a pin that drops and pulses, a player that starts, a call tile that rings when someone speaks, notifications that stack, results that drop in under a query, an order that counts its total up, a loading card that turns into the real one; every state is a number, the words are the film's, and `python -m motionkit.widgets --check` holds every word inside its card in every state; `python -m motionkit.widgets --sheet out/widgets.png --strips out/widgets-states.png` |
| paper that folds, puppets on pins | `papercraft.hinge(ctx, draw, a, b, papercraft.rise(k))`, `papercraft.puppet(ctx, x, y, h, papercraft.walk(u))`, `lit_cloth` | a flap or a pop-up page that folds on a line and darkens as it turns; a figure of straight card pieces pinned at the joints that walks, waves and bows, or the same one in a single colour on rods before a lit cloth ([sheet](docs/img/papercraft-puppet.jpg)) |
| a metro map of anything | `transit.Net()`, `N.line`, `N.station`, `N.river`, `N.legend`, `N.draw(ctx, k)`, `N.train` | a process or a journey as coloured lines at 0, 45 and 90 degrees: they bend and share a stretch by themselves, names find their own clear place, the map grows line by line, trains stop at the stations ([sheet](docs/img/transit-map.jpg)) |
| a technical drawing | `drafting.dimension`, `chain`, `cut`, `leaders`, `centre_line`, `frame`, `title_block`, `outline(heavy=)`, `stipple`, `solid`, `apart` | dimensions with arrows, hatched cut faces, part numbers whose lines never cross, a zoned border, a title block, turned parts shaded in ink; each draws itself on ([blueprint](docs/img/blueprint-drawing.jpg), [patent](docs/img/patent-drawing.jpg)) |
| handmade timing | `ON = 2` in the film, or `core.on_twos(t)` | the drawing steps on twos or threes while the camera stays smooth |
| faces that change | `faces.acting(ctx, x, y, r, [(0, 'neutral'), (2.0, 'happy')], t)` | expression changes eased over 0.2 s, never in one frame |
| framing | `framing.shot('close', framing.pair(res), on='pop-sam')`, `framing.report(shots)` | the camera for a shot size from the people's own anchors (16:9 and 9:16), and the cut checked as numbers: headroom, eyes on the third, lead room, no edge on a joint, the 180-degree line, a matching reverse, no jump cut ([below](#framing-shot-sizes-and-the-cut)) |
| vehicles | `vehicles.car(ctx, x, y, 620, 'hatch', 'primary', roll=d)`, `car_front`, `car_rear`, `width`, `car_angle`, `car_three_quarter`, `bus`, `bus_angle`, `truck`, `truck_angle`, `motorbike`, `bicycle`, `rider`, `roof_kit`, `train`, `track`, `plane`, `car_top`, `bus_top`, `truck_top`, `motorbike_top`, `bicycle_top`, `springs`, `Lane`, `link`, `fleet`, `light_cycle`, `draw_top` | five kinds of car (hatch, sedan, suv, pickup, van), a bus and a box truck that stay one size from the side, the front, the rear, any angle (`car_angle(yaw=)`, `bus_angle`, `truck_angle`) and from above, with the driver on the left in every view; wheels turn exactly as far as they travel (an angle view moves by its `ahead` step), the body dips, squats and leans on `springs()`, car doors open on their hinge and bus doors fold, headlights and brake lights fade up; traffic from above queues at a light with `Lane` (start waves, nobody stops in the box); roof kits make a taxi, a police car or an ambulance, a plain rider sits on the two-wheelers, and there is a train and an airliner; each returns anchors (driver, roof, plate, a sign panel or plane) so the film places its cast and words; `python -m motionkit.vehicles --sheet out/vehicles.png`, `--check` (wheels on the ground and rolling, one size in every view, doors, springs, queues; each with its self-test) |
| furniture and things | `props.sofa`, `tv`, `window`, `floor_lamp`, `bookshelf`, `picture`, `rug`, `table`, `chair`, `counter`, `fridge`, `coffee_machine`, `shelf_unit`, `wall_clock`, `plant`, `parcel`, `bin`, `mailbox`, `bed`, `nightstand`, `phone`, `desk`, `monitor`, `laptop`, `office_chair`, `whiteboard`, `cup`, `cafe_table`, `stool`, `pendant`, `stamp`, `binders`, `stanchion`, `push_button`, `backpack`, `umbrella`, `suitcase`, `helmet`, `headphones`, `handset`, `water_bottle`, `sneakers`, `coat_rack`, `guitar`, `basket`, `carton`, `wastebasket`, `door`, `microwave`, `wallet`, `notebook`, `desk_lamp`, `desk_fan`, `toaster`, `kettle`, `keys`, `tap`, `dresser`, `book`, `curtains` | rooms, kitchens, bedrooms, offices, cafes, shops and doorsteps in the film's brand: each thing is one colour, shaded; screens, notes, price tags and labels come back as blank boxes for the film's words; a window shows the sky of the hour; `push_button` is a real 3D push button with a label plate; shop shelves empty with one `stock` number; things move with one number (a door or a fridge swings open, a lamp switches on with a flicker, a kettle boils, a tap runs, drawers slide out, a page turns, curtains close or catch a breeze, a toaster pops, a fan spins up, a clock ticks, a phone buzzes); every new thing returns the box it needs in every state, and `python -m motionkit.props --check` holds it to its ground line and its box; `python -m motionkit.props --sheet out/props.png`, `--new out/props-new.png`, `--strips out/props-strips.png` |
| buildings and streets | `buildings.house`, `shop`, `apartment`, `tower`, `skyline`, `tree`, `street_lamp`, `traffic_light`, `road_sign`, `bus_stop`, `bench`, `fence`, `road` | a town in the film's brand: windows and lamps come on with one `lit` number (day to night), each on its own clock; a shop's awning clears the head of the tallest person; signs, boards and posters are blank boxes returned as anchors for the film's own words; `python -m motionkit.buildings --sheet out/buildings.png` |
| people in the background | `extras.stander(ctx, x, y, h, 'primary', t, seed=3)`, `extras.sitter(ctx, x, seat_top, h, 'accent', t, kind='mag')` | plain people for a crowd, a queue or a waiting room, with no face, so the cast stays the only one with faces: standing with the head down over a phone, from the back or from the side (`view=`), or seated over a phone, a magazine, a plate or under a cap (`kind=`); each leans and taps on its own clock; every scene uses them; `python -m motionkit.extras --sheet out/extras.png` |
| people | `figure.person(ctx, x, y, height, 'pop', 'wave', t=t)` | a skeleton with human joint limits, five builds, a cast of 19 people of many backgrounds and ten body types (very strong to very skinny), twelve hairstyles with or without a fringe, nine outfits (tee, tank, long sleeve, sweater, hoodie, a tee over a long sleeve, an open shirt or a jacket over a tee, a suit and tie), a sash of office in any stripe colours (`sash=`), period hats (`hat=`: a Panama with its brim turned down, a bowler, a top hat) and a high stiff collar (`collar='high'`), five kinds of facial hair (stubble, mustache, goatee, beard, long beard), eye shapes (round, almond, monolid, hooded) and face features (brows, cheekbones, nose, lips, freckles), 24 eased expressions (`'enjoy'`: eyes shut, into the song), a head that rolls sideways (`tilt=`) and sways slowly with the music (`figure.groove(t, t0, t1, T.beats)`: lands on the beats, eased in and out, never up and down), lip sync from timed words (`speech.lipsync`, nine mouth shapes; from the real sounds with `by='sound'`), a life of its own while it stands (`t=`: a breath, blinks, a look aside with the eyes ahead of the head; `blinks=False` holds the face), changes of pose that run through the body part after part (`figure.act_at(style, [(0, 'stand'), (1.2, 'wave')], t)`), a real side drawing of the head, a rim light that keeps every skin tone readable on dark scenes, head turns where every face mark turns with the head, a walk and a run with planted feet (`figure.walk`, `figure.run`: driven by the distance covered, the hip level, both feet in the air between a run's steps; `walk(..., energy=-1..1)` from a tired shuffle to a hurry, `run(..., speed=)`), one jump with its crouch and landing (`figure.jump(style, u)`) a climb with the feet planted on the steps (`figure.stairs(style, dist)`) a turn on the spot that pivots on one foot and then the other (`figure.turn_step(style, u, a, b)`) and sitting down or standing up over planted feet (`figure.sit_down(style, u)`, the seat from `seat_x` and `seat_y`), a whole flight of stairs up or down, with the first and last step and a hand on the rail (`figure.flight(style, dist, n=6, down=True, rail='L')`: every foot lands on the middle of a tread and stays, the weight drops onto each step going down, the rail from `figure.rail_h`), moves where the weight shows (`figure.pick_up(style, u)`; `figure.lift(style, u, load=)`, a squat lift with the hips above the knees that sets, strains and leans back further for a heavier box; `figure.carry_side(style, dist, load=, nm='R')`, the trunk bending away from a load in one hand; `figure.push(style, dist, load=, pull=False)`, the body angle telling the load; `figure.sit_hands(style, u, rest='knees'|'arms')`, the hands taking the weight on the knees or on a chair's arm rests from `figure.arm_rests`; `figure.kneel_down(style, u)`, run `1 - u` to get up), a head that turns, nods and tilts as a body and aims at a point (`person(..., look_at=(x, y))`, or `(x, y, depth)` toward the lens; the neck turns within its limits and the eyes do the rest), a nod and a shake that turn the whole head (`figure.head_yes(p, u, rotate=True)`, `figure.head_no(p, u, rotate=True)`), a shrug that lifts the shoulders (`figure.shrug(style, u)`, one side with `nm='R'`; any pose with `shoulders=0..1`), sitting cross-legged on the floor (`'sit-cross'`, fitted to the build) and getting there from standing (`figure.sit_floor(style, u)`), a kneel with a short step (`'kneel-short'`, `figure.kneel_down(style, u, short=True)`), lying down on the back or the side on a floor, a towel, a bed or a sofa (`figure.lie(ctx, x, y, height, build, on='back'|'side', head='left', pillow=px, knee=True)`: `r.rest['pillow']` says where to draw the pillow), lying back from cross-legged and getting up again (`figure.lie_back(style, u)`, `figure.get_up(style, u)`), a hand put on any 3D point within the joint limits (`figure.arm_to`), a sideways bend of the spine (`side=`), any gait with a named pose's arms (`figure.with_arms(walk(...), 'carry', st)`: walking with a box, on the phone), everyday poses fitted to the build (`'sit-chair'`, `'sit-type'`, `'kneel'`, `'lean'`, `'carry'`, `'phone-ear'`, `'phone-look'`, `'arms-crossed'`, `'hands-on-hips'`, `'point-up'`, `'point-at'`, `'thumbs-up'`, `'pockets'`, `'facepalm'`, `'watch'`, `'lap-type'`, `'wall-lean'` (the wall from `figure.wall_at`), `'cross-wait'`, `'tie-shoe'`; everyday moves `figure.head_yes(p, u)` and `figure.head_no(p, u)` over any pose, `figure.beckon`, `figure.stretch` (with a yawn), `figure.check_watch`, `figure.phone_walk`), hand shapes per hand (`handR='point'`: open, fist, point, thumb, grip, flat; the mitten stays the default) with the thumb on the anatomically right side at every angle, and props placed FROM the body (`seat_y`, `grip`, `hand_over`, `held_between`, `pedal_foot` with `sole`), a driver from the car's own numbers (`figure.drive(style, press, steer)`: the foot turns with the pedal, both hands turn with the rim, the wheel from `wheel_of(rig)`); `python -m motionkit.figure out/figures.png` (its parts run side by side; `out/figures.png "clothes,change"` runs only those) draws the cast, expression, head-turn, every-head (six angles, `-heads.png`), mouth, side-by-side, outfit, facial-hair, scene, run, moves (jump, stairs, turn on the spot, sitting down, tired and hurried walk), everyday-pose and hand sheets, the stairs (`-flight.png`), moves-with-weight (`-weight.png`) and everyday pose and move sheets (`-daily.png` in four views, `-daily-moves.png`), and checks hips, turns, faces, hair on the sides of the head (`side_hair_report`), readability, both gaits (`gait_report`: no sliding foot, no joint past its limit, the cycle closes), every pose's joint limits and feet, thumbs (`hand_report`) and the pedal foot (`pedal_report`) and every move (`figure.action_report`: a planted foot that slides, a hand that misses what it holds, a joint that pops or passes its limit, a first or last frame that does not meet the pose it joins; `flight_report`, `weight_report` that the load shows in the body, `daily_report` in four views), each with a self-test; the head and floor sheets (`-gaze.png`, `-floor.png`) and `gaze_report`, `head_report`, `floor_report`, each with a self-test |
| two people | `together.handshake(ctx, x, floor_y, height, t, t0, a='pop-sam', b='pop-nana', view=0)` | two people of the figure rig who touch, each move a function of time with its phases: `handshake` (reach, clasp, pumps, release), `high_five` and `fist_bump` (wind-up, hit, recoil), `hug` (arms open, step in, arms round, squeeze, part), `shoulder` (a pat or a steady hand), `hand_over` (offer, reach, both hold, let go; the thing is drawn by your callback and gripped by its end), `talk` (the speaker gestures, the listener nods, turns from a list of `(t0, t1, who)`) and `stroll` (side by side in step); any two builds of the cast, any `view` (0 side-on, 35 or -35 three-quarter); each call returns where and when the contact is (`contact`, `hits`), both boxes and `planned` (False when the pair cannot reach); which arm is in front of which body comes from depth; a touching hand is a traced 3D hand (about half a second a hand a frame: preview with fewer frames); `python -m motionkit.together out/together/together.png` draws the sheets and checks every contact, hands in bodies, planted feet, limb lengths, joint limits, pops and the paint order; also `toast` (glasses rise on arcs and meet rim to rim, then each drinks), `point_at` (one points, the other follows the arm; `gaze` puts a head on a thing), `back_pat` (from a step behind; the one patted looks round), `stroll(start=, stop=)` (a first step from standing, a stop with the feet together) and `walk_up(then=...)` (two walk up to each other and run straight into a handshake or a hug, checked across the seam); a face the lens sees stays readable (an arm covers at most a quarter of it), hands that meet touch within 3 px on every frame of the contact, a reaching hand travels on an eased arc; `help_up` (one kneels, the other braces a foot back and leans back to pull them up), `carry` (a box lifted level by two, walked in step, set down together), `pass_across` (both seated at a table sized from their builds; a book slides over and the other draws it home), `walk_up(then='toast' | 'hand_over')` (walk in with the glass or the parcel already in hand), `dance_turn(hand='R')` (one lifts the other's hand over the head; the other spins once on the ball of one foot and lands on the beat; nothing slides) and `high_five(views=...)` (a plan that keeps the arms off the faces for a film's own camera); a pull must lean back, a carried thing stays level; `walk_off(first='handshake' | 'hug' | 'high_five' | 'fist_bump' | 'shoulder', to=90, steps=4)` (a facing move that ends in a walk with no cut: each turns on the ball of the inside foot while the other foot steps round, then on that one, and they set off side by side on the same beat; `moved` says how far they went, `follow=True` keeps them in place), `toast(drink='primary')` (the drink in a brand colour that stands out from the place) |
| animals | `animals.animal(ctx, x, y, 220, 'dog', dist=d, gait='trot', expr='happy', t=t)` | one quadruped skeleton (spine, neck, head, four IK legs with a thigh or shoulder, a hock or knee, a cannon and a hoof or paw, a tail chain with follow-through, ears; the trunk and neck one smooth outline through withers, back, croup, belly and breast, shaped per kind with `prof=`) and thirteen animals as parameter sets (dog, cat, horse, cow, sheep, goat, pig, fox, bear, deer, lion, giraffe, mouse) drawn to scale with `animals.SCALE`; a four-beat walk, a trot and a level gallop whose feet stay planted (phase from the distance covered), a halt that steps into the stand (`settle=`) while the head goes on a little and the tail and ears swing on and die out, a spine that arches and stretches in the gallop, a head that nods in the walk while the shoulders stay level, a belly that breathes, six poses eased with `animals.blend` (stand, sit, lie, eat, look_up, alert), eight named expressions with ears and tail that act, `talk=` and `chew=`, markings (`markings=('stripes', 'socks', 'patches')`), a collar and `animals.leash`, a rider from the people rig with reins (`animals.ride`), attach points (`animals.anchor`: back, mouth, collar); birds too (`animals.bird`: songbird, duck, crow; stand, perch, a walk with planted feet and a head thrust, a wing beat with `animals.glide` for the path and `animals.flock` for a loose V, a duck that swims); `animals.fish` swims by a body wave, `animals.herd` places many without twinning, `animals.acting` eases from one expression to the next; `animals.front` sits the animal facing the camera with the whole `faces.EXPRESSIONS` menu and a head tilt; any angle with `yaw=` and `pitch=` (a three-quarter walk toward or away from the camera, moved by `animals.travel(dist, yaw, pitch)`; a turn-around through the front or the back with the far legs behind the near ones, `animals.heading`), a tail, ears and mane that follow the gait late, a head that looks at a point with the neck doing its part (`look_to=`) and leans into a hand (`lean_to=`); with a person of the figure rig: `animals.pet` (the hand lands on the head, the nose or the back and the animal leans into it), `animals.feed` (from the open hand; the neck stretches to it) and `animals.fetch` (the throw, the run out, the pick-up, the run back); animal with animal: `animals.sniff` (two greet), `animals.in_file` (follow the leader) and `animals.land_on` (a bird comes down onto a back); `animals.measure` gives an animal's anchors without drawing it; `python -m motionkit.animals out/animals.png` draws the family, pose, expression, gait, three-quarter, turn, follow-through, people and fetch sheets on two brands and checks sliding feet (also in the turned views), looping cycles, grounded poses, leg order, pops across a turn and every contact, each check with a self-test; more animals to scale: a rabbit and a squirrel that bound (`gait='hop'`), an elephant whose trunk swings late, a turtle that pulls its head in, a hen with a wattle that follows (`animals.bird(..., 'chicken')`), a penguin that waddles and an owl that turns its head right round (`animals.upright`), a frog that jumps one arc (`animals.frog(..., jump=u)`); the back of the head and body drawn from behind; with people: `animals.leap` onto a sofa or a lap (`animals.lap_of`, `animals.on_lap`), `animals.rub` (a cat in front of one shin and behind the other), `animals.walk_dog` (a taut lead that keeps its length); eyes and whiskers that survive `look.character` in any look |
| mascots | `mascots.mascot(ctx, x, y, 1.0, shape='drop', expr='happy', gesture='wave', t=t)` | an original brand mascot in one call, or defined once with `mascots.Mascot(...)` and reviewed on its own sheet (`.sheet(path)`): twelve plain bodies (blob, drop, bean, box, cloud, flame, star, egg, ghost, leaf, bolt, badge) whose attach points are measured on the body's own path, the 16 faces of `faces`, noodle or stick limbs with mitten hands, eighteen gestures by name eased with `gesture_at` (idle, wave, point, cheer, shrug, think, facepalm, clap, hold with a `hand` anchor for a prop, thumbs, sit, sleep, dance, hold_up, push, hips, cover), a walk and a run with planted feet (`walk=`, `run=` px covered), a legless `scoot`, a one-arc `jump`, `drop_in` and `pop_in` entrances, nine accessories (hat, cap, headphones, glasses, bow tie, scarf, antenna, crown, cape), tops (tuft, sprout, ears, horns) and marks (belly, spots, stripes, cheeks) cut by the body, a face that turns (`turn=`), eight emotes drawn as shapes (`pulse` eases them), `from_seed` for a crowd without twins, `meet` for two mascots whose hands really touch (a high-five, a prop handed over), `reach_to=` to send a hand and `look_to=` the eyes to any point, `crowd` (no twins, a cheer that runs through it), `say` (a speech bubble from the mascot's anchors, kept in the frame), `sign` (a card on the raised hands) and `peek` (over an edge, hands on it); a front walk with weight (it sinks as a foot lands, rises over the planted leg, leans over that foot and rolls the other), a `sit` with the soles turned to us and the hands down beside the body, hands that travel round the head and never across the face when a gesture changes, `jump_arms` and `scoot_squash` (anticipation, stretch, a squash that keeps the volume, a settle), a breath and a blink at rest, `glance` for the eyes and `turn_to` (the eyes go first, the face follows), `groove` (a bounce on the beat, a sway on the bar and accents, from a track's beat times, eased in and out); `python -m motionkit.mascots out/mascots.png` draws the sheets on the flat and the sticker brand and in every style of `styles/`, and checks attach points, reach, the mouth, pops between every pair of gestures on every shape, hands crossing the face, foot drift, the walk's bounce, the groove, the jump and the meeting hands |
| rigged mascots | `rig.Skeleton`, `rig.Skin`, `rig.Warp`, `rig.ik2`, `rig.Spring`, `rig.States`, `rig.player_page` | Rive/Spine-style rigs: bones that bend ONE vector outline (anchors and handles weighted, auto weights), a warp lattice, two-bone IK, spring physics for ears and tails (exact when a frame is drawn alone), keyframes with Rive's elastic ease, pose mixing and a state machine with cross-fades, gradient fills, and a page that plays recorded vector frames live with sound; guides (captions and overlays the player can hide); a player clip can loop or be a grid of stills picked by the pointer (`grid=[nx, ny]`: pointer-follow); tried in `examples/mascot-lab` (findings in `docs/MASCOT-RIG.md`); `python -m motionkit.rig` runs its checks |
| drawn mascots (art first) | `drawn.Art()`, `drawn.pen([(x, y, r), ...])`, `art.add(part, shape, colour, keys=, clip=)`, `art.limb(...)`, `drawn.act(plan, t)` | a mascot as an illustrator's drawing, the way Rive and Lottie mascots are made: a hundred or more hand-placed shapes (vertices with a corner radius, so a straight side sits next to a curved one), one view, on a layer tree with pivots; a shape can be clipped by another (shade, tongue, pupils), an outline redrawn with the same vertices morphs (mouth shapes, blink, breath), two soft arms end in drawn paws, poses are reached with a dip and an overshoot; the paint order is the order of `add` and never changes; the first drawing is Capi in `examples/mascot-lab/capi.py` (151 shapes, 23 parts; `python examples/mascot-lab/capi.py out/capi` draws its sheets); `python -m motionkit.drawn` runs its checks |
| keyed character animation | `timeline.Clip(120).swing('body.dy', (0, 6), every=30).stagger({'head': 7})`, `timeline.Show().play('base', clip)`, `timeline.blink()`, `timeline.glances(t1)`, `timeline.measure(fn)` | animation built the way Rive's character files are (read key by key from Rive's own samples): poses a few frames apart on many channels, a cubic curve per key (Rive's default, a fast-out, an anticipation that backs away and overshoots, a parabola for what is thrown), every part taking the beat a few frames after the part it hangs on, clips on layers that mix (a base loop, a weight shift, a look with the eyes ahead of the head, a blink that shuts, holds and pops open) with crossfades, a clock that locks a clip to a song's beats, and a measure that says how many channels move and how far apart the parts take the beat; the owl, the bee and the snail of `examples/mascot-lab/critters.py` stand, act, dance, hop, fly and crawl on it; `python -m motionkit.timeline` runs its checks |
| forms that turn | `turn.View(yaw)`, `turn.outline([v.ring(...), v.ball(...)])`, `turn.nearer(a, b)` | a long animal seen from any direction: its body is a chain of rings, balls and slabs in its own space and its outline is worked out for the way it faces, exact and all curves; marks and lines ride on the form and leave at its edge (`seen_line`, `spot`, `plate`); what is behind from the front and in front from behind changes little by little under a clip, so nothing pops; `drawn.Art` takes a function of the pose as a shape; the bee and the snail of `examples/mascot-lab` turn all the way round on it; `python -m motionkit.turn` runs its checks |
| any mascot from a spec | `presets.build(spec, pal)`, `presets.vehicle(spec, pal)`, `character.standard_poses(ch)`, `character.say(lips.at(t))`, `character.travel(ch, dist)`, `character.audit(ch)` | a mascot as a short dict of presets (head, ears, muzzle, nose, hair, body, feet, tail, marks, clothes, accessories; a car, a truck or a bus with a face) built into 100 or more shapes on one contract, so the same poses, lip sync, head turn and travel move any animal, child or vehicle; `python -m motionkit.presets` builds every preset and audits it; `python -m motionkit.mascot_test <cast file>` is the standard test every mascot passes (every side, pose, expression, talk, travel, no pops); a zoo of 43 mascots on five body plans (upright, crawler, flyer, four legs, bird with wings) in `examples/mascot-lab/zoo.py`; the guided path is the `make-mascot` skill; `python examples/mascot-lab/crew.py out/crew` |
| animals with any number of legs and wings | `anatomy.grown(fn)`, `anatomy.Tube(points, radii, colour, kids=[...])`, `anatomy.leg(...)`, `anatomy.spot(...)`, `anatomy.gait(4)` | an animal grown as one tree of forms in space: a body, legs with toes and claws, wings, a tail, a neck, a head with its eyes, as many of each as it has; at every point of the picture what is nearest is what is painted, so a leg goes behind the belly, comes out under it and passes in front of the next one by itself, from any side and with nothing that pops; `gait` and `step` walk two legs or twenty; `anatomy.Anatomy` puts such limbs on a hand-drawn body (the owl and the bee of `examples/mascot-lab`), and `anatomy.wrong_layers` compares what is painted with what is really nearest; seven examples in `examples/mascot-lab/beasts.py` (flamingo, fox, dragon, ladybird, spider, octopus, centipede); `python -m motionkit.anatomy` runs its checks |
| puppets (whole mascots, every angle) | `puppet.Puppet(design, pose_fn, x, y, s).draw(cv, t)`, `puppet.walk(t)`, `puppet.run(t)`, `puppet.idle(t)`, `puppet.wave(u)` | a mascot as balls and soft tubes posed in 3D and drawn flat and borderless: a design is one dict (torso, head, snout or beak, ears, tail, hair, spikes, limbs with elbows and knees, clothes by part colour, extras such as a scarf or a bobble hat), a pose is flat numbers (`turn` in degrees for any angle, head yaw/pitch/roll, hands and feet placed by 3D IK, lean, twist, squash, face channels), so one rig gives front, three-quarter, side and back and one walk or run is right from every side; the face is laid on the head's surface (it turns with it and hides behind its edge, the mouth and eyes slide a little toward the viewer so a profile keeps them); the paint order is fixed and never flips (a part that changes side dissolves by depth), forms of one colour merge into one outline with curved joins (`puppet.merge`), head outlines are designed for the front and the side and morph between them (`head_shape`), ears, spikes and chest tufts are designed flat shapes standing in space (`puppet.plate`), a face is a region of the head that closes against its edge as it turns (`Blob.patch`); arms are the body's colour with a contact shade where they cross it; ears, tail, hair and extras trail with weight (exact when a frame is drawn alone); `rig.hull` keeps a limb whole when it points at the camera; four designs and their review sheets in `examples/mascot-lab` (fox, penguin, dinosaur, child); `python -m motionkit.puppet` runs its checks |
| phoneme lip sync | `lips.from_words(words, 'pt-br')`, `lips.from_rhubarb(audio, text)`, `lips.envelope(audio)`, `lips.Lips(segs, env).at(t)` | the nine cartoon mouth shapes (A closed to X rest) from espeak-ng phonemes in English, Portuguese and ~100 more languages (a sung word holds its vowel), or from Rhubarb Lip Sync on the audio; loudness scales the jaw, a damped spring eases every mouth parameter, closures always read; letters when espeak-ng is missing; `python -m motionkit.lips` runs its checks |
| robots and bots | `robots.robot(ctx, x, y, height, kind='desk', expr='joy', pose='wave', t=t)` | six original kinds in one function (a boxy desk bot on two legs, a round hovering drone, a tracked rover, a bot balancing on one wheel, a tall android, a small chat companion), coloured by brand names (`body=`, `trim=`, `screen=`, `led=`), with antenna, panel and rivets as options; a screen face for machines (`robots.screen_face`: the 16 expression names of `faces` as LED eyes and mouth, plus `loading`, `error`, `offline`, `scan` and `speak`, voice bars driven by `talk`; `robots.talk_level(speech.lipsync(words), t)` opens a robot's mouth on the same timed words as a person's; a change shuts the old face to a line and opens the new one, `robots.expr_at`); thirteen poses (idle, wave, point, think, cheer, shrug, carry, type, slump, present, hips, salute, open) on segmented arms with shoulder, elbow, wrist and claw, eased with `robots.blend_pose` / `robots.pose_at`; movement from the distance covered (`dist=`): a walk with planted feet, wheels that turn by distance over radius, a hover that drifts sideways and never bobs; `robots.travel(t, t0, t1, x0, x1)` gives the x, distance, stride and facing of a move that starts and ends at rest, `robots.look_to` points a face at a thing; an industrial arm solved to a target (`robots.arm`, `arm_path`: pick and place with the prop at the returned grip point) and `robots.swarm` (many small bots, each on its own clock, no twins side by side); `robots.conveyor` (a belt whose lugs and rollers move by the distance run, so what rides on it does not slip); `robots.pet` (a four-legged robot pet in side view: a trot with planted feet from `dist=`, `sit=`, a wagging tail, the same screen face); states eased in with `state=` and `state_k=` (`damaged`: head askew and twitching, a limp arm, `robots.sparks`, `robots.smoke`; `charging`: cable, `robots.battery`, the drone lands; `sleep`); `robots.boot_at` / `shutdown_at` switch one on and off (dark screen, loading, face; the body straightens); `reach={'r': (x, y)}` sends a claw to a point (a button, a hand-over), solved from the shoulder and eased with `reach_k`; `turn=` from the front through three-quarter to the side, both ways (the face and chest slide round, the far arm goes behind the body, a side-view walk swings the arms); every kind has its own head around the screen (`head_style=`: `box`, `visor`, `dome`, `hood`; chat and drone carry the screen on the body) and its own hand (`tool=`: `claw`, `hand`, `welder`, `brush`, `screwdriver`, `tray`, `magnet`, one per wrist) and returns `tool_l` / `tool_r`, the working point, where a carried prop is drawn; `robots.crane_hook` (a cable, a hook and a slung load that swings with `swing_at`); `robots.pad` and `robots.dock_at` (a drone lands on a pad: eased descent, thruster off, the shadow growing); `python -m motionkit.robots out/robots.png` draws the screen, family, pose, gait, work, state, turn, reach and pet sheets on two brands, and one sheet of eight other looks and checks foot slide, wheel travel, arm joints, hover, the arm's reach and the swarm; `robots.walk_to()` plans every footfall of a walk from standing to standing, so no foot slides at the start or the stop; a drone flies at a height with `alt=` and carries a load on cords with `robots.sling()`, swung by `robots.swing_at()` (it lags a start, swings on at a stop and settles); `robots.route(kind, s, t, t0, points)` walks, rolls or hovers along floor points, slows into corners, turns to the way it goes and stops with a settle, feet never sliding; the android has jointed hands (`hand=`, `wrist=`, `aim=` to point at a thing, `held=` for a thing in the grip) within elbow and wrist limits; `robots.GEAR` tools (wrench, scanner, tablet, broom, watering can) in a hand (`held={'r': robots.holding('broom', t, k)}`) or a claw (`tool={'r': 'can'}`); machine moves with `robots.servo_at` (quick, a hair past, a dead stop) and `robots.gesture` (nod, shake, scan, look, shrug), a dance loop that closes with `robots.groove(t, beat)`; with a person of the figure rig: `robots.handover`, `robots.point_show` and `robots.high_five` (the person's hand placed by `robots.person_reach`); every kind reads from its black silhouette alone, and box-like parts show their side at three-quarters; `robots.hold2('box'|'tablet'|'broom', x, y, s, kind)` gives the keywords for a thing held in both hands (`grip=`, `both=`); `elbow='down'` hangs an elbow under a reach at or below the shoulder (handovers use it); `turn=` runs on from 1 to 2, seen from behind; `robots.route()` shows a path going away from behind, and with `horizon=` walks a floor in perspective, smaller with distance; the android's visor wraps its head, so a head shake reads |

[examples/emotion-reel](examples/emotion-reel/film.py) shows all 24 expressions, each named on screen, acted by pairs from the cast:

https://github.com/user-attachments/assets/9f7b4f32-063a-401d-9c00-e020787517e9

## Places to set a film in

A film happens somewhere: a desk at 3 AM, a standup, a video call, a server room, a stage. Those places live in
[scenes/](scenes/README.md), each drawn once with named anchors (where people stand, where a screen's content
goes), ready framings for 16:9 and 9:16, and one **dial** from calm to chaos that a film eases up as the story
escalates. Scenes draw with the style layer, so each one takes on every look. The registry also says which place
carries which moment: song sections, kinds of joke, explainer beats.

![Every ready scene, each at dial 0 and dial 1](docs/img/scenes.jpg)

`python -m motionkit.scenes` lists them; all 50 are ready (a new place starts as a recipe: written down, and built by
the first film that needs it). [examples/scene-tour/film.py](examples/scene-tour/film.py) uses five of them with people:

https://github.com/user-attachments/assets/8fa8a65e-3f33-4cef-be36-1bc235705e7f

## Seams between places

A change of place is a designed moment, not only a cut. `motionkit/transitions.py` has twenty-two. The first twelve: a brush wipe, an
iris out of any shape, a whip pan with a real smear, a push through into the next place, mist, smoke and snow veils,
a flash, a light leak, a wind wipe that carries streaks, a match cut that slides one shape onto the next, a paint-in
(darkest first), a page turn (the old picture curls away like a comic page), a dissolve and a soft wipe. A film lists them by the cut they sit on:

```python
from motionkit import transitions as tr
SEAMS = {T.bar_near(8.0): tr.iris(x=960, y=260),       # the red beacon opens on the next place
         T.bar_near(16.0): tr.whip(),                   # a whip pan, smeared along the move
         T.bar_near(24.0): tr.veil('mist')}             # mist thickens over A and thins over B
```

During a seam both shots keep moving, each under its own camera, and lyrics and captions are drawn after it. The
check stops a seam that is off its bar line or one that shows bare canvas at an edge, and
`--seams out/seams.png` draws five frames across every seam (add `--parts` to a sheet to get short, wide pictures
that can be read in a chat or on a phone). [examples/seams](examples/seams/film.py) joins eleven
places with ten of them, each named on screen:

![Every seam of the Seams demo: before, a quarter, the middle, three quarters, after](docs/img/seams.jpg)

Nine more carry the cut on a shape: `panels` (flat brand-colour panels sweep across, the motion-graphics wipe),
`slide` (B shoves A out, with a gutter if you want one), `blinds`, `clock` (a radial wipe round a dial of the
picture), `tiles`, `dots` (a halftone wipe), `doors`, `spin` and `glitch` (the signal tears, for a digital break
only). [examples/seams-shapes](examples/seams-shapes/film.py) joins the same eleven places with them:

![Every seam of the second seams demo](docs/img/seams-shapes.jpg)

## Effects: hits, fire, weather, light

`motionkit/vfx.py` draws what happens around a hit, a fast move, a fire or a storm, each as one call that is a pure
function of time. A one-shot is fired at a moment and is gone when it ends; a continuous one is endless, never a
loop, and already going on the first frame:

```python
from motionkit import vfx
vfx.pop(ctx, t, hit, x, y)                         # ring + rays + dots behind the thing that lands
vfx.dust(ctx, t, hit, x, ground_y)                 # low clouds skidding away from a landing
vfx.sparks(ctx, t, hit, x, y)                      # streaks that arc under gravity and burn out
vfx.smoke(ctx, t, x, y); vfx.fire(ctx, t, x, y)    # a chimney, a campfire: no t0, they are always going
vfx.rain(ctx, t, ground=900)                       # slanted rain with splashes on the ground line
```

| When | Calls |
|---|---|
| on a hit | `ring`, `rays`, `pop`, `sparks`, `puffs`, `dust`, `impact_star`, `bolt` |
| on something shiny or fast | `glint`, `shine` (a band of light across any shape), `swoosh` (the arc of a swing), `ribbon` (the trail of a moving point), `streaks`, `focus_lines` |
| fire and light | `smoke`, `fire`, `embers`, `beam`, `spotlight` |
| weather | `rain`, `snow` |

Every one grows from nothing and eases away (`python -m motionkit.steady vfx` plays each one and finds no pop), takes brand colour names, and
draws the same pixels for the same seed. [examples/vfx-reel](examples/vfx-reel/film.py) shows them all, named on
screen:

![The VFX reel: twelve frames, every effect named](docs/img/vfx-reel.jpg)

A second round covers the bigger events and feelings: `vfx.explosion`, `vfx.firework` (it bursts ON the hit, the
rocket climbs before), `vfx.confetti`, `vfx.splash`, `vfx.bubbles`, `vfx.arc` (electricity held between two points)
and `vfx.emote` (ten marks over a head: `exclaim`, `question`, `heart`, `anger`, `sweat`, `zzz`, `note`, `idea`,
`dizzy`, `shock`). [examples/vfx-reel-2](examples/vfx-reel-2/film.py) shows them:

![The VFX reel, part two: explosion, firework, confetti, splash, bubbles, arc, emotes](docs/img/vfx-reel-2.jpg)

## Light that falls on things

`motionkit/light.py` is light as a drawn thing that follows one source. A `light.Light` (where it is, its colour,
its strength) drives a whole shot: move the light and the shadows, the rim, the rays and the flare move with it.

```python
from motionkit import light
D = light.day(0.72)                                 # one number round the clock: 0 midnight, 0.5 noon, 0.75 dusk
light.sky(ctx, D, t)                                # the sky of that hour, with its sun or moon and stars
tree = light.cutout(ctx, draw_tree, light.box(x, ground_y, 520))    # capture anything drawn (a person, a prop) once
light.lit(ctx, D.light, tree)                       # its cast shadow, then the thing, then shade and rim
light.ambient(ctx, D)                               # the hour's tint over the land
light.flare(ctx, D.light)                           # the lens answers the sun; cover= fades it behind things
```

| When | Calls |
|---|---|
| the hour | `day` (sun and moon, sky colours, light colour, shadow length and direction from one number), `sky`, `ambient` |
| a shadow on the ground | `cast` (thrown away from the light, longer as the light gets lower, soft with `soft=`), `long_shadow` (the flat-design long shadow of a word or an icon), `lit` (shadow, thing, shade and rim in the right order) |
| light on a shape | `rim` (a bright edge on the side that faces the light), `shade` (the side away from it a tone darker) |
| light through things | `window` (the bright shape a window throws on a wall or a floor, with the shadows of its bars, drifting with the hour), `rays` (god rays through the gaps of what stands before the light, slowly alive, with dust), `occlusion` and `covered` (how much of the light is hidden) |
| the lens and the lamp | `flare` (ghosts, a ring and a streak on the line from the light through the centre of the frame), `glow`, `dark` (the room goes dark except round each light), `warm_up`, `dying`, `flicker`, `beat` (a lamp as a number over time) |

Everything takes brand colour names and draws nothing at strength 0. `python -m motionkit.light` runs its checks (a
shadow points away from its light and lengthens as the light lowers, the flare's parts lie on one line, the rays
never flicker, the day turns smoothly round the clock, the sun's shadows run parallel, a rim lights only the outer
edge, each lamp leaves its own pool in the dark, a thing held before a light covers it) and prints what each call
costs at 1920x1080. `window(..., opening=(x, y, w, h))` lets the light in only through a gap, such as between
curtains.

`motionkit/daynight.py` takes the brand itself through the day, by the same number as `light.day`:

```python
from motionkit import daynight
with daynight.at(tau):                              # type, cards, line art: at night a light ink on dark paper
    look.title(ctx, 'STILL HERE', 960, 300, 160, 'ink')
with daynight.at(tau, place=True):                  # any scene of scenes/ at that hour
    PARK.back(ctx, t, dial)
k = daynight.lamp(tau, i, 5)                        # window i of 5: they come on one after another
def post(fr, t): return daynight.glow(fr, tau)      # what is lit glows, by night only
```

![One street at seven hours: day, golden hour, sunset, the moment the ink flips, night, late night, dawn](docs/img/day-hours.jpg)

A scene whose dial already runs from day to night (`city-street`, `park`, `living-room` and others) lights its own lamps
with the dial: use the dial there, and `daynight.at` for the scenes that have no hour of their own.
`python -m motionkit.daynight` checks the contrast of ink on paper round the clock in every style;
`--sheet out/hours.png --scene park,map` draws any scene at the seven hours.

[examples/light-reel](examples/light-reel/film.py) shows them, named on screen:

![The light reel: one day of one person, from the sun up over her house, the curtains opened on the morning patch, a cloud over the noon sun, a shaft in the woods and her hand over the sunset flare, to a switch and a dying lamp at night and the title under the next sunrise](docs/img/light-reel.jpg)

## Liquids

`motionkit/liquid.py` draws liquids in the flat look, as readable shapes with good timing. A level comes from its
vessel's own shape, a pour raises it by exactly what lands, and a tilted glass keeps its surface level.

```python
from motionkit import liquid as Q
g = Q.Fill('glass', 300, vol=0.4, col='juice', pose=(960, 900, 0.0))   # or pose=lambda t: (x, y, tilt): it sloshes
b = Q.Fill('bottle', 380, vol=0.85, col='juice', pose=tilting)
Q.Pour(b, g, t0=1.0, t1=5.0).draw(ctx, t)       # arcs, thins, glugs, splashes; the glass fills by what landed
Q.drip(ctx, t, x, y, period=1.25, to=floor_y)   # a tap that leaks, on a loop; drip_times() puts drops on beats
Q.splash(ctx, t, t_hit, x, y, 160)              # crown, drops on arcs, a jet, rings
```

| When | Calls |
|---|---|
| in a vessel | `Fill` (glass, tall, mug, bottle, jar, flask, tube: level from the profile, meniscus, slosh, foam, `kick` ripples; `glass=` tints the glass), `tip` (knocked over), `Fill.splash` and `Fill.rings` (a splash that stays in the vessel: the crown fits the surface, drops fall back in, rings stop at the walls) |
| moving liquid | `Pour` (stream from a lip into a vessel or onto the floor), `drip` (`into=fill`: the drop lands in a vessel), `drip_times`, `splash`, `rings`, `drop_in` (something dropped in: plunge, bob, float or sink) |
| outdoors | `rain`, `puddle` (rain rings; `glow=` puts a street lamp in it), `sea` (rolling bands; `after=` and `ride` put a boat on a wave), `wave_line` |
| drinks | `fizz` (bubbles that pop), `steam` (soft curls), `Spill` (a puddle that spreads, stops at a table's edge, drips off) |

Colours are names (water, coffee, tea, milk, juice, soda, lemonade, paint, slime, honey, wine, sea), mixed from the
brand unless it names them. `python -m motionkit.liquid out/liquid/liquid.png` writes the sheets and runs the
checks: volume kept through a pour, a tilted surface stays level, a drop keeps its area, a slosh settles, nothing
outside its vessel, every loop closes, a spill stops at its edge, a splash stays in its vessel.
[examples/liquid-reel](examples/liquid-reel/film.py) shows them, named on screen:

![The liquid reel: a cat watches a dripping tap and drops into a glass, a pour, a glass slid under its nose, ice into soda, sugar into coffee, one jug shared into four shapes, rain on a puddle, a bottle head-butted into the sea, and the glass knocked over to drip off the counter while the title fills](docs/img/liquid-reel.jpg)

## Cloth, ropes and things that hang

`motionkit/cloth.py` moves what hangs and blows, with a seeded wind that has gusts on a clock. Every thing lags
when its anchor starts, swings on past a stop and settles. A frame comes from t alone (any order, any process),
and `loop=L` makes the last frame the first.

```python
from motionkit import cloth as K
w = K.Wind(1600, gusts=0.7, seed=3)                       # px/s; or Wind(lambda t: ..., angle=, z=)
K.Flag(x, y, 700, wind=w, design=K.Emblem(K.Stripes(('primary', 'paper', 'primary')), 'star')).draw(ctx, t)
cape = K.Cape(lambda t: K.rig('pop-sam', x(t), floor, 520, pose=pose(t), yaw=30))
K.wear(ctx, t, [cape], 'pop-sam', x(t), floor, 520, pose=pose(t), yaw=30)   # in front of or behind the person by the view
K.Sign(a, b, 300, 170, drop=100, knocks=[(1.25, (520, 0, -300), (0.2, 0.75))]).draw(ctx, t, face=paint)
```

| When | Calls |
|---|---|
| in the wind | `Wind` (gusts, turbulence, `loop=`), `gust()`, `Flag`, `Banner`, `Bunting`, `Windsock` (`.fill(t)`), `Washing` (a line with things pegged on it), `Kite` |
| on a person | `Cape`, `Scarf`, `wear()` (layers them by the view), `rig()`, `joint()`, `walker()` (a run or walk that starts and stops) |
| hanging | `Rope` (rope, cable, string, chain; an end can move; `end=` a weight), `Sign` (a board on two chains, `knocks=`), `Pendant` (a lamp and its light), `Tassel` |
| loose | `Ribbon`, `streamers()` |

`python -m motionkit.cloth out/cloth/cloth.png` writes the sheets and runs the checks: links keep their lengths,
fixed points stay fixed, things settle, loops close, a new process draws the same frame, and nothing passes through
its pole or the body that wears it. [examples/cloth-reel](examples/cloth-reel/film.py) shows them, named on screen:

![The cloth reel: a lamp swung by a slammed door, a sign on chains, bunting over a street, the washing, a flag, a runner's cape, a scarf in a gust, a windsock filling, a kite](docs/img/cloth-reel.jpg)

## Moves: entrances, exits, emphasis

Anything you already draw can arrive, leave or ask for a look with one `with` round it (`motionkit/moves.py`). The
block is drawn as one thing about a pivot, so a fade fades the whole object and a swing hangs from its nail:

```python
with moves.enter(ctx, x, y, t, hit, 'drop', land=True):      # it LANDS on the hit
    look.card(ctx, x - 150, y - 100, 300, 200)
with moves.emphasis(ctx, x, y, t, T.at('this one'), 'tada'):  # once, then it rests
    draw_badge(ctx, x, y)
with moves.leave(ctx, x, y, t, t1, 'fall'):                  # it tips over and drops out
    draw_sign(ctx, x, y)
with moves.life(ctx, x, y, t, t0, t1, 'rise', 'shrink'):     # in at t0, gone at t1
    draw_note(ctx, x, y)
```

Fourteen entrances (`moves.ENTER`), eleven exits (`moves.LEAVE`) and twelve emphasis moves (`moves.EMPHASIS`): pop,
drop, swing, flip, roll, unfold; shrink, fly, fall, squeeze; pulse, wiggle, shake, nod, tada, jello, heartbeat, hop.
Every one is eased, happens once and settles. [examples/moves-reel](examples/moves-reel/film.py) shows them all on
the same card, each named:

![The moves reel: every entrance, exit and emphasis named](docs/img/moves-reel.jpg)

## Lines that draw themselves

`motionkit/lines.py` is the pen: any path draws from its start to its end, a word is written, an arrow grows with
its head on the tip, a diagram is wired box by box. Everything takes `k` (0 nothing .. 1 all there):

```python
k = C.smooth(C.lin(t, t0, t0 + 0.6))
lines.draw_on(ctx, lambda: C.star_path(ctx, x, y, 190, 86), k, 'paper', 8)   # any cairo path
lines.write_on(ctx, 'written', x, y, 150, k, 'paper')                        # outlines first, then it fills
lines.circle_it(ctx, x, y, 235, 115, k)                                      # the oval a hand draws round it
lines.arrow(ctx, a, b, k, 'accent', bend=0.3)                                # curved, dashed or two-headed
lines.callout(ctx, (x, y), (lx, ly), k, 'the detail')                        # dot, leader, label
lines.connector(ctx, a, b, k, 'elbow')                                       # the wire between two boxes
lines.pulse(ctx, wire, t)                                                    # data running down that wire
lines.marching(ctx, selection, t)                                            # marching dashes
lines.coil(ctx, a, b, k, col='primary', col2='secondary')                    # an old telephone's coiled cord
```

Also `underline`, `cross_out`, `tick`, `bracket`, `hatch` (a pen filling a shape), `grid`, and `trim` / `point` to
put your own thing on the tip of a line. [examples/lines-reel](examples/lines-reel/film.py) shows them all:

![The lines reel: draw-on, write-on, hand marks, arrows, a wired diagram](docs/img/lines-reel.jpg)

## Numbers and charts that move

`motionkit/data.py` animates figures. A counter rolls its digits like a meter and keeps its width while it counts;
charts take `k` (0 nothing .. 1 all there):

```python
data.count(ctx, 0, 12480, k, x, y, 96, 'paper', suffix=' users')   # eased count-up on rolling digits
data.odometer(ctx, price, x, y, 110, decimals=2, prefix='$ ')      # any value, digits roll as it changes
data.ring(ctx, x, y, 112, 0.72 * k)                                # a progress ring
data.donut(ctx, x, y, 130, [5, 3, 2], k)                           # shares sweep in; lw = r makes a pie
data.gauge(ctx, x, y, 170, v, zones=[(0.5, 'secondary'), (0.8, 'accent'), (1.0, 'primary')])
data.line_chart(ctx, box, values, k)                               # the line draws, its area follows
data.hbars(ctx, box, values, k, labels, show_values=True)          # a ranking, bar after bar
data.timeline(ctx, x0, x1, y, ['idea', 'build', 'test', 'ship'], k, now=3)
```

Also `progress` and `sparkline`. A very fast count gains a digit within one frame; list that moment in the film's
`FORENSICS` or slow the count. [examples/data-reel](examples/data-reel/film.py) shows them all:

![The data reel: counters, ring, gauge, progress, line chart, donut, ranking, timeline](docs/img/data-reel.jpg)

For a chart with a source, as a newspaper prints it, `craftlooks.editorial_chart` writes each name at the end of its line
and moves names that would touch apart, `craftlooks.annotate(..., clear_of=)` finds a callout a place off every line and
label, and `craftlooks.editorial_bars` and `pictogram_rows` keep long numbers and names in their box
(`python -m motionkit.craftlooks out/news.png` draws this page; its data is made up):

![A newspaper page of made-up data: seven lines that end close together with their names apart, two callouts, bars, pictograms](docs/img/editorial-chart-labels.jpg)

For a process, a journey or a system, `transit.Net` draws a metro map. Give each line a few grid points and each station
its name: the bends, the lines side by side, the rings where lines meet and a clear place for every name are found for
you, and `N.draw(ctx, k)` grows it line by line (`python -m motionkit.transit out/map.png`, `--strip` for its growth):

![A made-up metro map of how a film gets made: four lines, a river, two trains, a legend](docs/img/transit-map.jpg)

To show how a thing is built, `drafting` puts a drafter's marks on it: dimensions, cut faces, numbered parts, a border and
a title block, each drawn on by k in the order of a plotter. The same calls work white on blue (`blueprint`) and in ink on
old paper (`patent-drawing`); `python -m motionkit.drafting out/sheet.png`, with `--patent` or `--strip`:

![An invented humming top as a blueprint: front view with dimensions, a cut through it, a view from above, a title block](docs/img/blueprint-drawing.jpg)

## Camera moves

One `Camera` moves every shot: eased keys, a punch and a shake on a hit, cuts. Six more moves are one call each:

```python
CAM.roll(8.0, 0.0).roll(12.0, 0.06)                  # a slow Dutch tilt; the view tightens to hide the corners
CAM.handheld(0.0, 6.0)                               # the frame breathes like a camera on a shoulder
CAM.follow(lambda t: plane_xy(t), 18.0, 24.0)        # the view chases a moving thing on a soft spring
CAM.crash(26.25, zoom=2.1, x=960, y=560)             # a crash zoom that lands ON the beat
CAM.vertigo(30.8, 34.8, 0.9)                         # the dolly zoom: far layers swell, the subject holds
CAM.orbit(36.0, 42.0, 110, 0.16)                     # a hold that keeps drifting on a slow circle
```

[examples/camera-reel](examples/camera-reel/film.py) draws one place in depth (`depth.layer`) and changes only the
camera, each move named:

![The camera reel: key, roll, handheld, follow, crash, vertigo, orbit](docs/img/camera-reel.jpg)

## Framing: shot sizes and the cut

Where the camera stands comes from the people's own numbers: `framing` reads each person's head top, eyes, chin,
waist, knees and feet off the rig (without drawing) and returns the camera for a shot size, in 16:9 or 9:16:

```python
from motionkit import framing as FR, together as TG
a, b = FR.pair(TG.play(None, 'talk', x, y, h, t, 0, 'pop-sam', 'pop-iris', FR.over_view()))
CAM.cut(7.5, *FR.shot('over-shoulder', (a, b), on='pop-sam'))                      # over her shoulder onto him
CAM.cut(10.0, *FR.shot('over-shoulder', (a2, b2), on='pop-iris', zoom=ots.zoom))   # the reverse, the same size
EXPECT = [FR.expect([wide, two, ots, rev, insert, FR.move(mcu, cu), cu_rev, FR.move(two, wide)])]
```

Sizes: wide, full, medium-wide, medium, medium-close, close, extreme-close; and over-shoulder, two-shot, insert.
`framing.report` checks a cut list as numbers: headroom by size, eyes on the upper third, lead room where a person
looks, never a frame edge on a joint (chin, neck, waist, knees, ankles), a balanced two-shot, the 180-degree line,
a shot and its reverse at one size with eye-lines that meet, and no jump cut (a size step or 30 degrees).
`python -m motionkit.framing` runs the self-test (every rule catches its broken case); `--sheet
docs/img/framing.jpg` draws every size in both shapes.

![Every shot size from the people's own numbers, 16:9 and 9:16](docs/img/framing.jpg)

[examples/framing-reel](examples/framing-reel/film.py) is one scene of two people talking, cut by these rules: an
establishing wide, a two-shot, shot and reverse over the shoulder, an insert, a push-in on the turn, matched
close-ups and out wide, each shot named with its numbers:

![The framing reel: wide, two-shot, over the shoulder and reverse, insert, push-in, close-ups, out wide](docs/img/framing-reel.jpg)

## Frame effects for a moment

The finish of a look lives in `post()` for the whole film (grain, glow, halftone). `motionkit/fx.py` also has
fourteen effects meant for a moment: eased in on a hit or a mood and back to nothing, where `k = 0` is the plain
picture.

```python
def post(fr, t):
    fr = fx.shockwave(fr, ease.out_cubic(C.lin(t, hit, hit + 1.2)), 0.5, 0.6)   # a ring that bends the picture
    fr = fx.zoom_blur(fr, pulse(t, hit))                                         # the smear of a fast push-in
    return fx.grade(fr, mood(t), saturation=0.0, warmth=-0.5)                    # the memory goes grey and cold
```

| For | Calls |
|---|---|
| a hit | `zoom_blur`, `chroma` (a lens's colour fringe), `shockwave`, `bulge`, `negative` |
| a mood | `grade` (exposure, contrast, saturation, warmth, lift), `leak` (a light leak), `letterbox`, `ripple` (heat, water, a dream) |
| where to look | `spot` (all but one circle goes dark), `blur` (a focus pull), `tilt_shift`, `streak` (anamorphic light) |
| a break | `mosaic` (blocks that cross-fade between sizes, so nothing crawls), `glitch_hit(fr, t, hit)` (the signal tears on one hit and is whole again 0.3 s later) |

![One glitch: the frame before the hit, the hit, and the nine frames after it](docs/img/glitch-hit.jpg)

[examples/fx-reel](examples/fx-reel/film.py) plays each on a place from the scene library:

![The FX reel: one frame per effect, at its strongest](docs/img/fx-reel.jpg)

## Easing, paths and keys

`motionkit/ease.py` is how a thing gets from here to there: every curve family (`in_`, `out_`, `inout_` of quad,
cubic, quart, quint, expo, circ, sine, back), `out_elastic`, `out_bounce`, `spring(f, damping)`, `steps(n)`, any CSS
`bezier(x1, y1, x2, y2)` with five named interface curves (`STANDARD`, `ENTER`, `EXIT`, `SNAP`, `SWIFT`), and
`reverse`, `mirror`, `mixed`, `chain` to build curves from curves. On top of them:

```python
from motionkit import ease
size = ease.Keys([(0.3, 18), (1.6, 46, ease.out_back), (3.2, 24)]).at(t)      # a number, a point or a colour, keyed in time
x, y, angle = ease.Path([(240, 760), (520, 330), (860, 640)]).at(k)            # a smooth route, walked at an even speed
x, y = ease.arc(a, b, k, lift=170)                                             # from a to b on an arc, not a line
```

The module's docstring says which curve for what (arrive on an `out_`, leave on an `in_`, cross on an `inout_`,
never linear). [examples/ease-reel](examples/ease-reel/film.py) runs them side by side, each with its graph:

![The ease reel: every dot makes the same trip, only the curve differs](docs/img/ease-reel.jpg)

## Kinetic type

`lyrics.Block` sets sung lines on their syllables (`style='outline'` sets them as comic lettering with no plate, so they never hide the action); `motionkit/kinetic.py` moves everything else that is type: a
title card, a headline, one word that must land. Each call draws one line at second `t`, eased in, and out with `t1=`:

```python
from motionkit import kinetic
kinetic.cascade(ctx, 'HELLO', x, y, 120, t, t0, way='spin', order='centre')   # letters, one after another
kinetic.stack(ctx, ['SHIP', 'IT ON', 'FRIDAY'], box, t, t0)                    # a poster: lines set to one width
kinetic.swap(ctx, ['FAST', 'CHEAP', 'GOOD'], x, y, 96, t, [1.0, 2.0, 3.0])     # one slot, the word rolls over
kinetic.slam(ctx, 'DONE', x, y, 250, t, hit)                                   # lands ON the hit and rings
```

Also `typewriter` (with a cursor), `scramble` (a decode that settles from the left), `tracking` (a film title
closing its letter-spacing), `mask_rise` (words from behind their own baseline), `highlight`, `underline`,
`fill_up` (type that fills like a glass) and `wave`. [examples/type-reel](examples/type-reel/film.py) shows all
twelve, named on screen:

![The type reel: fifteen frames, every move named](docs/img/type-reel.jpg)

### Type in two colours

Use `kinetic.outline` for an unfilled word. A `kinetic.knockout` cuts the letters out of a solid plate so the
artwork underneath stays visible. A `kinetic.window` clips a pattern to the letters. Each uses a baseline in
pixels and returns the advance, or yields it inside the window. Set `lw` and `pad` as fractions of cap height.

```python
from motionkit import core as C, kinetic, style

def poster(ctx, t):
    ink = style.CURRENT.ink
    C.rect(ctx, 0, 0, C.W, C.H, style.CURRENT.bg)

    def pose(c, when, age):
        if when < 0:
            return
        x = C.W / 2 - 300 * (1 - C.clamp(when / 0.6))
        if age:
            kinetic.outline(c, 'GO', x, 300, 160, lw=0.025)
        else:
            kinetic.knockout(c, 'GO', x, 300, 160)

    kinetic.echo(ctx, t, pose, n=3, dt=0.08)
    with kinetic.window(ctx, 'AGAIN', C.W / 2, 720, 220):
        for y in range(340, 800, 14):
            C.rect(ctx, 0, y, C.W, 9, ink)
```

The echo draws the oldest sample first. The callback gets the context, time in seconds and an age that counts
down to zero for the current pose. A sample can precede the start of the shot. Skip those samples in the
callback. Choose the same ink for every outline to keep the design in two colours.

## Preview before the render

`python -m motionkit.live film.py` serves the film at http://localhost:8765/ and plays it in the browser within
seconds (only the sound is mixed first). Nothing is rendered or encoded: the page asks for the frames just ahead of
the sound, every core draws them at half size (`--scale 0.33` for heavy films), and the newest ready frame is shown,
so a heavy shot may play below 30 fps while the sound, which is the clock, keeps the sync. Pause and the exact frame
is drawn. The fades are there, picture and sound. Save any file of the film and the page reloads it at the same
moment. Keys: Space plays, arrows step a frame, `[` and `]` jump shots, L loops a shot, S slows down, R reloads,
`?t=12.5` opens at a time. `--host 0.0.0.0` opens it to a phone on the same network. A 2:20 song plays at a full
30 fps on four cores. Review and iterate here; the master (`render.py --out`, every check, forensics) is rendered
once, after the film is approved.

For someone who cannot open that page, `python -m motionkit.preview film.py` writes `out/preview/<film>/preview.mp4` and `preview.html`: every frame at the
film's speed, drawn at half size (960x540) with a fast encoder, the same sound mix as the master (in sync, a stretch
cut with `--from/--to` gets its own slice of the sound) and the film's `FADES`. It skips the checks and the forensics,
so it is ready in a fraction of the render time. `--serve 8765` serves the player: the seek bar marks every shot,
Space plays, arrows step a frame, `[` and `]` jump shots, L loops a shot, S slows down, `?t=12.5` opens at a time.
The MP4 alone plays on a phone. `--fps 15 --scale 0.33` is rougher and faster still, for blocking. Iterate on
previews; the master (`render.py --out`, every check, forensics) is rendered once, after the preview is approved.

## Expectations: what each shot must do

A contact sheet shows how a shot looks; it cannot say that the price lands before the button, or that the car
really drives right. A film writes that down in `EXPECT`, and `--check` judges it on the measured trace (every
text, and every box a film tags with `core.log_box`):

```python
from motionkit import expect
EXPECT = [
    expect.visible('YOUR TITLE', by=0.5, until=3.9),      # on screen by 0.5 s, still there at 3.9 s
    expect.before('YOUR TITLE', 'drawn in code', gap=1.0),
    expect.moves('car', 'right', 2.0, 4.0, at_least=300),  # and never steps back on the way
    expect.still('card', 4.2, 8.0),                        # a thing at rest stays at rest
    expect.in_frame('logo', margin=0.04),                  # whole, inside the safe area, whenever it is drawn
    expect.at('car', 4.0, x=1500), expect.gone('YOUR TITLE', by=4.5),
]
```

A failure says what happened and what to change (`first on screen at 1.67s, 0.67 s late: start its entrance 0.67 s
earlier, or set by=1.67`), and a tag that never appears gets its closest names (`did you mean 'YOUR TITLE'?`).
`python -m motionkit.expect film.py` lists every tag with when it is on screen and where it starts and ends: the
facts to write the list from. An unknown brand colour name gets the same "did you mean".

## Physical sense: people at desks, screens, held things

`motionkit.workdesk` draws a person at a desk with everything they use in ONE camera: desk, chair, monitor or laptop,
keyboard, mug, phone, can, bottle. The props are placed around the seated body (the desk top under the forearms,
the seat at knee height, the screen a little under the eyes at reading distance; held things sized by the hand) and
drawn with the person's own yaw and pitch, so a screen always faces its user and layer order comes from the geometry.

```python
from motionkit import workdesk as WD
r = WD.draw(ctx, x, floor_y, height, build='pop-sam', view='three-quarter', device='monitor',
            items=('mug', 'phone'), holding=('mug', 'handle'), screen=lambda c, w, h: ...)
r.problems            # [] when the shot makes physical sense
```

Views: `front`, `three-quarter`, `side`, `three-quarter-back`, `over-shoulder`, `behind`, `low-side` and
`face-and-screen` (the screen cheated 35 degrees toward the lens, the most a person still reads it at: no single
camera sees a face and the screen it faces square on). `workdesk.hold(ctx, rig, 'mug', how='body')` puts a mug, can,
bottle, phone or pen in any hand. The hand is one 3D hand (`motionkit/hands.py`: palm, knuckle line, jointed fingers
and an opposing thumb in human ranges) whose fingers close onto the thing until they touch, drawn flat with no outline;
about 0.6 s a hand at film size. The
sleeve, arms, torso and head cover the thing and the hand pixel by pixel wherever they are in front (`hands.cover`). What covers what comes from one 3D
model of the person, chair, desk and devices (`motionkit/occlude.py`), never from per-view rules.

![Every view, monitor and laptop](docs/img/workdesk-views.jpg)
![Every grip at every angle](docs/img/workdesk-grips.jpg)

```bash
python -m motionkit.workdesk --check                    # every build x view x device x grip, with self-tests
python -m motionkit.workdesk --sheet out/views.png      # the views above at full size
python -m motionkit.workdesk --grips out/grips.png      # the grips above
python -m motionkit.sense films/<slug>/film.py          # before every preview: full-size crops + sense.md
```

`motionkit.sense` is the step before every preview: it crops every hand, held thing, screen and desk item at 100 %
from three moments of every shot, runs the staging checks, and fails until `sense.md` beside the film answers, for
every shot, who uses what, what stands on what, what each hand holds, the layer order, the camera and sizes, and the
cause of every move. `examples/desk-reel` is the test bench (it passes). The rules behind it are in
[`docs/postmortems/2026-12-11-desk-reel-3d-order.md`](docs/postmortems/2026-12-11-desk-reel-3d-order.md). They cover
order from one 3D model, grips, furniture built as one object, hair and sleeve layers, and the seam between
same-coloured parts.

## Craft checks: what an outside review would catch

`--check` also runs the craft checks (`motionkit/craft.py`), rules an outside review of three demo reels found that
no other check caught:

- **END**: the words on screen at the end are whole, at rest and at full strength for 1.5 s before the end (before
  the fade to black when the film has `FADES`). A title that lands 0.6 s before the end is never read.
- **LABEL SEAM**: no words ride through a seam. While a designed seam lays two shots together, the words of both
  never show in the same place at once, and the seam never carries words off the frame edge. Draw a shot's heading
  and name chips in the film's `overlay`, above the seams, with `a = transitions.words_alpha(SEAMS, t)`: they fade
  out into each seam and in after it.
- **SEAM FLOOR**: a film over 20 s has at least one designed seam (`SEAMS`) where the place or the story turns.
- **RANDOM**: every random number of an item is drawn before the item can be skipped (`continue`). Drawn after, the later
  items take other numbers the moment one is skipped, and sparks, confetti or papers jump for one frame.

```bash
python -m motionkit.craft film.py                         # the craft checks alone
python -m motionkit.craft film.py --only board,standins   # two more, on request: the storyboard, grey stand-ins
python -m motionkit.craft --selftest                      # each check catches its broken case
```

## Checks on the rendered file

`--check` looks at the film before it renders; some faults only show in the MP4. After every render,
`motionkit.forensics` decodes it small and reports, with their times: a thing that appears, vanishes or flashes in
one frame (a **pop**), a **jump** of the whole picture, a **frozen** stretch, a brightness **dip**, and the sound
more than 20 ms off the song at the start or the end. Cuts, seams, camera punches and shakes and the film's `HOLDS`
are skipped; a meant finding goes in `FORENSICS = [(t0, t1, 'why')]`. `--strip out/found.png` crops each finding
at full size: before, on it, after.

You don't have to render first: `--draw` reads the same thing straight from the code, with the frames drawn at half
size. A three-minute film takes about two minutes on four cores. Run it before you show anyone a preview.

```bash
python -m motionkit.forensics --draw film.py --strip out/found.png   # before any render (picture only, 16:9 films)
python -m motionkit.forensics --draw film.py --all                   # the findings the film lists as meant, too
```

Every delivered file opens from black over 0.5 s and closes to black over 1.5 s, picture
and sound together; `FADES = (in, out)` in a film changes the lengths and `FADES = None` leaves them out. The render adds them
after the checks and the forensics, so frame 1 is still checked as the hook. Its first run found pops in four of the shared scenes (lights, notes and mugs
switching on in one frame, a log that jumped a line at a time); they are fixed.

## What is inside

| Path | What it is |
|---|---|
| `motionkit/` | the engine: drawing, type, brand tokens, camera, acting, ambient motion, depth, people, moving lyrics, timing, beats, checks, renderer, live preview, catalog, templates and batches |
| `tools/check_all.py` | every check of the kit in one command: `python tools/check_all.py`; `--quick` for the ones that take seconds, `--list` for the names |
| `tests/` | the engine's own tests: `python -m unittest discover tests` (`check_all.py` runs them too) |
| `motionkit/steady.py` | plays every effect, lettering, move, transition, line and drawing manner of the kit frame by frame and says what pops: `python -m motionkit.steady` (or one of them: `python -m motionkit.steady vfx`) |
| [docs/AUDIO.md](docs/AUDIO.md) | narration and music: ElevenLabs, fal.ai, Suno, word timings, beats |
| [docs/RULES.md](docs/RULES.md) | the rules the kit enforces, and which ones are checks in code |
| `examples/kerfuffle/` | a 55 s promo ad for a made-up product: voice-over, music bed, sound effects |
| `examples/one-user/` | a 3 minute song video with moving lyrics |
| `examples/goat-on-my-car/` | a 2 min 20 s song video led by pictures: an acting goat, a street, a sky from dawn to night |
| `examples/thank-you/` | a 15 s template made in three versions, one per row of `customers.csv`; `extremes.csv` tests its limits |
| `examples/blank/` | the smallest film that renders. Copy it to start yours |
| `examples/kit-tour/` | a 31 s review film, one shot per technique: ambient motion, the hand-drawn line, acting, depth, glow, risograph, people |
| `examples/scene-tour/` | a 20 s review film: five scenes from `scenes/` with people on their anchors |
| `examples/places-tour/` | a 24 s review film: six places built from the vehicles, buildings and props (a road trip that brakes, an avenue with a bus, a cafe, a meeting, a bedroom, a keynote) |
| `examples/emotion-reel/` | a 36 s demo: all 24 expressions, each named on screen, acted by pairs from the cast |
| `examples/seams/` | a 33 s demo: eleven places joined by ten transitions on the bar lines of its music bed, each named on screen |
| `examples/seams-shapes/` | a 33 s demo: the same places joined by the nine shape seams (panels, slide, blinds, clock, tiles, dots, doors, spin, glitch) |
| `examples/vfx-reel/` | a 21 s demo: the 21 drawn effects of `motionkit/vfx.py` (hits, sparks, smoke, fire, rain, lightning, light), each named on screen |
| `examples/camera-reel/` | a 42 s demo: one place in depth and seven camera moves (keys, roll, handheld, follow, crash zoom, vertigo, orbit) |
| `examples/moves-reel/` | a 24 s demo: every entrance, exit and emphasis of `moves.py` on the same card, and a small scene made of `moves.life` |
| `examples/lines-reel/` | an 18 s demo: paths and words that draw themselves, marks by hand, arrows, callouts and a diagram wired with pulses |
| `examples/data-reel/` | a 12 s demo: rolling counters, a ring, a gauge, a loading bar, a line chart, donut and pie, a ranking, a timeline |
| `examples/vfx-reel-2/` | an 18 s demo: explosion, firework, confetti, splash, bubbles, electric arc and the ten emote marks |
| `examples/fx-reel/` | a 33 s demo: the fourteen momentary frame effects of `fx.py`, one per place, eased in and out |
| `examples/ease-reel/` | a 24 s demo: 18 easing curves side by side with their graphs, then a path, an arc and keyed values |
| `examples/type-reel/` | a 21 s demo: the twelve kinetic type moves of `motionkit/kinetic.py`, each named on screen |
| `examples/light-reel/` | a 41 s demo: one day of one person, in clock order: the sun up over her house (`light.day`, `light.sky`, `light.cast`), the curtains opening on the morning patch (`light.window(opening=)`), a cloud crossing the noon sun (`light.covered`), her rim against the sky (`light.rim`, `light.shade`), a shaft in the woods (`light.rays`), her hand over the sunset flare (`light.flare`), a switch and a dying pendant at night (`light.warm_up`, `light.dying`, `light.dark`), and the title under the next sunrise (`light.long_shadow`); the sun is carried across match cuts |
| `examples/liquid-reel/` | a 40 s demo: a cat that can't take its eyes off liquid carries the liquids of `motionkit/liquid.py` (a dripping tap, drops into a glass, a pour, a slide and slosh, ice into soda, sugar into coffee, one jug shared into four shapes, rain on a puddle, the sea), and at the end knocks the glass over so the spill drips off the counter as the title fills; each effect named on screen |
| `examples/together-reel/` | a 40 s day out for Nana's birthday: a hug off the morning train that turns into a walk off out of the picture, a high five, a fist bump, a present walked up the high street, a hand up in the rain, a toast at sunset, the walk home and a dance turn at night; each touch is snapped into a strip of photos with a tally, and the photos land as the album under the title |
| `examples/robots-reel/` | a 35 s demo: a house robot's day (it boots, reads its jobs off a tablet in both hands, walks away down a server aisle in perspective, scans a rack while a desk robot welds, sweeps, shakes its head at a coffee and nods at a battery, carries a parcel and hands it over, then the family dances), each move named on screen |
| `examples/cloth-reel/` | a 27.5 s demo: the cloth and ropes of `motionkit/cloth.py` as the wind gets up (a lamp swung by a slammed door, a sign on chains, bunting, the washing, a flag, a runner's cape, a scarf, a windsock, a kite), each named on screen |
| `examples/framing-reel/` | a 29 s demo: two people talking in the park, cut by the framing rules (establishing wide, two-shot, over the shoulder and its reverse, insert, push-in on the turn, matched close-ups, out wide), each shot named with its numbers |
| `examples/day-reel/` | a 50 s demo in claymation, a story with a running object (a scarf): a kettle that pours (`liquid`), a message, keys and a door, a windy walk with the dog (`walk_dog`, `cloth` bunting), a hug and a scarf handed over (`together`), home under a low sun (`light.day`), the dog brings the forgotten scarf to the sofa (`figure.lie`, `animals.leap`); people drawn in the look with `look.character`, every shot framed and checked with `framing` |
| `styles/` | every look the kit can make: ready (a film was approved in it), built (the kit draws it, with a sample sheet) or a recipe |
| `scenes/` | the places a film can happen in, ready or as a recipe, and which place suits which moment |
| `.claude/skills/make-video/` | the guided skill (also installable as the `motionkit` plugin) |
| `CLAUDE.md` | the standing rules Claude follows when it works in this repo |

A film is one Python file:

```python
from motionkit import core as C, look, style
from motionkit.timing import Track

S = style.load('brand.json')                    # every colour and font
TRACK = T = Track.load('timing')                # when each word is said, where the beats are
DUR = 12.0
AUDIO = 'audio/voice.mp3'

def hello(ctx, t):
    look.backdrop(ctx, t)                                       # the brand's drifting backdrop
    k = C.land(t, T.at('hello'))                                # 0 -> 1, arriving ON the word
    with C.at(ctx, C.W / 2, 540, scale=k):
        look.title(ctx, 'HELLO', 0, 80, 220, 'primary')

cut = T.beat_near(T.at('and now'))                              # cuts sit on beats
SHOTS = [(0.0, cut, hello), (cut, DUR, next_shot)]
```

## Licences

The code is under the MIT licence ([LICENSE](LICENSE)); [NOTICE.md](NOTICE.md) lists what it does not cover. Fonts: Lilita One, DM Sans, DM Mono, Archivo Black,
Bangers, Space Grotesk and Unbounded are under the SIL Open Font License; Permanent Marker is under the Apache
License 2.0. Each licence file sits beside its font. The audio under `examples/` is demo material so that the
examples render; it is not licensed for reuse.
