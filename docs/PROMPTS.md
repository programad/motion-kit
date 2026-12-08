# Build your own generator: ten prompts

Give these to Claude Code (an Opus or Fable class model), **one at a time**, in an empty repo. After each one,
look at what it made, say what is wrong in plain words, and move on only when it is right. Replace every `<...>`.

You need Python 3.10+, ffmpeg, and an idea of the look you want (a few reference images help a lot).

The order matters: **look, engine, checks, cast, sound, storyboard, shots, review.** Skipping ahead to "make me a
video" is what produces a video you throw away.

---

### 1. Ground rules

```
We are building a tool that draws motion-graphics videos entirely in code: Python draws every frame with
pycairo, ffmpeg encodes. No video-generation models, no stock footage.

Create CLAUDE.md with these standing rules:
- You cannot watch a video or hear audio. You review by rendering still frames and contact sheets and looking
  at them, and by checks in code. Say plainly what you could not check.
- Every remark I make about a video becomes a written rule in docs/RULES.md or a check that stops the render.
  Never fix a remark only in the one film.
- One brand file holds every colour, font and line weight. A film never contains a hex code.
- Nothing appears or disappears in a single frame. No looped motion. Frame 1 is already moving.
- API keys come from environment variables. Never print, log or commit one.
```

### 2. The look, before any engine

```
The videos are for <who and what>. The look: <three adjectives and a reference, for example "flat shapes, thick
outlines, hard shadows, like a sticker sheet">. Brand colours: <hex codes, or "propose a palette">.
Fonts: <names, or "pick two open-licence fonts and download them into the repo with their licence files">.

Draw 3 different style frames (1920x1080 PNG) of the same scene: a title, a character, a card with text.
Show me all three side by side. I will pick one.
```

Then lock it:

```
I pick frame <n>. Change <...>. Now lock the look:
- brand.json: colours by role (bg, ink, paper, primary, secondary, accent), fonts, outline, shadow, radius, texture.
- a look module with ONE function that draws any shape in this manner, and card, pill, title, bubble and
  backdrop built on it. Films will call these and never draw a bare fill.
Redraw the style frame using only brand.json and the look module, and show me.
```

### 3. The engine

```
Write the engine as a small package:
- core: easing (with a minimum ease time), text drawn from the font's own outlines so it looks the same on every
  machine, containers that fit text into a box, basic shapes.
- the film contract: a film is one Python file with DUR, SHOTS = [(start, end, draw_function)], and optional
  AUDIO, CAM (camera), post (frame effects).
- the renderer: frames go to ffmpeg in parallel chunks, audio is mixed and loudness-normalised, output is
  1920x1080 at 30 fps, with an optional second copy under a size limit.
- contact sheets: one frame per shot, or a strip of the times I give.
Prove it with a 6 second test film and show me its contact sheet.
```

### 4. The checks

```
Add checks that run before every render and stop it when one fails:
- safe area: all text, and everything that logs its box, stays inside the screen with a margin on every frame.
  Things in flight and deliberate bleeds are exempt.
- cuts: every cut is within 0.05 s of a beat, unless the film lists it with a reason.
- hook: frame 1 is a full picture, and at least a third of the screen changes in the first half second.
- dry pass: every frame draws without an error; a failure names the second it happened.
Show me each check failing on purpose, then passing.
```

### 5. Cast and props

```
Design the cast: <mascot, characters, product screens, props>. Each character is one function with a menu of
named expressions and one fixed size. Original designs only: nothing that resembles an existing mascot or logo.
Draw one review sheet with every character, every expression and every prop. I review the sheet before any film.
```

The three examples' sheets, for what to expect: [Kerfuffle](img/kerfuffle-cast.jpg), [One User](img/one-user-cast.jpg),
[Goat on My Car](img/goat-cast.jpg).

### 6. Sound first

For a voice-over (see [AUDIO.md](AUDIO.md) for the three ways to generate it):

```
Here is the script: <...>. Generate the narration with <the ElevenLabs connector | the ElevenLabs API | fal.ai>.
Save the audio, and the time of every word as timing/words.json. Pick or generate a music bed and detect its
beats into timing/beats.json. Add a helper so a film asks "when is this word said" and never types a second.
```

For a song:

```
The song is <file>, the lyrics are <...>. Get the time of every sung word (the music tool's alignment, or
Whisper) into timing/words.json and check it against the lyrics line by line. Detect beats and bar lines into
timing/beats.json. Tell me which lines you are unsure of.
```

### 7. The storyboard, as a table

```
Write the storyboard as a table, no code yet. One row per shot: start and end (on beats), the words heard, what
is on screen, what moves, what lands on which word. Rules: shot 1 is the hook; one idea per shot; a joke lands
on its word; no shot repeats the layout of the shot before it.
```

For a song, add:

```
Lyrics are moving type, not karaoke: every line is a block placed in the free part of its own shot, every word
lands on its syllable, and a check stops the film if two lines in a row sit in the same place.
```

### 8. Build it shot by shot

```
Build shot 1 only. Render a strip of 6 frames across it and look at them yourself before you show me. Fix what
you see: overlaps, text too small for a phone, empty areas, anything cut off by the edge, a word that lands on
the wrong moment. Then the next shot. After the last one run every check and show me the contact sheet of the
whole film.
```

### 9. The review loop

Watch the render at normal speed, on your phone. Then:

```
Remarks: 1) <...> 2) <...> 3) <...>
For each remark: fix it in this film AND turn it into a rule in docs/RULES.md or a check in code, so it cannot
come back in the next film. Then show me before and after frames for each fix.
```

### 10. The second film, or a new look

```
New film on the same kit: <brief>. Reuse the cast and props. What is missing goes into the cast file, not into
the film.
```

```
Same films, new look: <describe it>. Change only brand.json and the look module. Show me the same contact
sheet before and after.
```

---

## When it looks wrong, say it like this

| You see | Say |
|---|---|
| it feels like slides | "Something must move in every shot from its first frame, and every cut is on a beat." |
| it feels like karaoke | "No fixed lyric plate. Each line gets its own place and its own entrance." |
| things blink in | "Nothing pops in one frame. Ease everything over at least a quarter of a second." |
| characters bob up and down | "Sway side to side, slowly. Never bounce on the beat. Props never dance." |
| sizes drift between shots | "Give every character one size in a chart and check it on the contact sheet." |
| text is cut off or tiny | "Text lives in containers that fit it, and the safe-area check runs on every frame." |
| the same mistake again | "Make it a check that stops the render." |
