# Craft: a story worth watching

`docs/RULES.md` keeps a film correct. This page is about keeping it alive: how a song or a script becomes a
story told in pictures, so that every few seconds the viewer sees something new that means something. The
`make-video` skill sends you here before the storyboard (step 8) and again before the render.

The test of a good film: mute it, and the story still reads from the pictures alone. Hide the pictures, and
the words alone still make sense. Each carries the story, and neither only illustrates the other.

[`craft-example.md`](craft-example.md) walks through one film from the plot to a storyboard that passes, with the
ideas that were dropped and what an outside review found. Read it once before your first film.

## 1. Read the words as a story before you draw anything

1. Write the plot in five lines: who wants what, what goes wrong, how it gets worse, the turn, the last laugh.
   A song that is a list of jokes still has a plot: find the one person things happen to.
2. Name the cast from the words (the "I", the mum, the robot...) and give each one a want and a face for it.
   A thing that acts (an AI, a shop, a truck) is a character with a face or a body of its own.
3. Find the **running object**: the one thing that comes back and grows (40 panettones, a bill, a bug count). It
   carries the escalation dial across the film and becomes the punchline at the end. Keep it one object in one
   place a viewer learns (the same timer on the same wall, not a phone in one shot and a screen in the next), big
   enough to read on a phone.
4. Find the **payoff**: the last line usually turns the joke back on someone. Save a close-up and silence for it.

## 2. One line, one picture that acts it

For every line of the lyrics or script, write what the viewer SEES happen, not what the line says:

| The line says | A picture that only illustrates | A picture that acts it |
|---|---|---|
| "the robot did the maths" | a robot | a calculator on its face-screen: 18,90 x 40 |
| "the doorbell rang" | a door | the doorbell rings, the robot turns, a ding on the beat |
| "she sold forty and she's happy" | mum smiling | a queue, a card machine saying APROVADO, a counter ticking up |

Rules of thumb:

- **Make numbers and words literal.** A price is a price tag, a payment is a receipt that rolls out, a question
  is a prompt card with two buttons, a sign is hand-lettered on cardboard. These diegetic props (receipts, tags,
  phone screens, card machines, signs) are where the jokes land; one per shot at least.
- **Every shot has a verb**: something starts, arrives, breaks, falls, opens or is handed over during it.
  A shot where only the type moves is a slide.
- **A reaction shot** after a big event (a face going from happy to shocked, eased) is worth more than another
  wide shot of the event.

**The ideas round.** For every line, write three pictures before you pick one. The first is usually the one that
only illustrates; keep the one where something happens to a thing on screen, and list the two you dropped in the
storyboard's `ideas` column (the storyboard check asks for them).

## 3. Variety: change something every shot

Two shots in a row never share all of: place, framing, who is in it, and the main colour. Pace: about one shot
per sung or spoken line, so a new picture every 3 to 4 seconds on average (the film this guide was learned from cut
34 shots in under two minutes), and no shot longer than 8 seconds without a new framing or a new event inside it.
Plan a mix:

- **Places**: three to five, with a home scene that the chorus comes back to, each return a little more wrecked
  (the dial). Interiors and exteriors alternate; at least one shot leaves the places for a graphic picture
  (a title burst, a grid of 40 things, a phone close-up).
- **Framing**: wide (where are we), medium (who does what), close (a face, a hand, a screen). No more than two
  shots in a row at the same size. The camera moves in every shot: a slow push, a pan that follows, a punch on
  a hit (`CAM.punch`), a sideways shake on an impact (`CAM.shake`).
- **Scale of the joke**: start small (one item), grow (forty), overflow (they are under the sofa, in place of the
  gas cylinder), then a new use (a stall), then the reversal (the truck leaves).
- **Lyric placement**: alternate columns and bands, plan them with the action (RULES, Layout and type).

## 4. What goes in a scene

A checklist for every shot of the storyboard. A shot with fewer than five of these is probably boring:

1. A **place** with depth: a background layer, a middle, a front (`motionkit.depth`), and a light that moves.
2. **A character acting**: a pose that changes, an expression that changes on a word, a mouth that sings or
   talks when it is their line (`speech.lipsync`).
3. **The prop that carries the line** (section 2).
4. **The running object** at its current size.
5. **Something alive in the world**: string lights blinking, a bobble swinging, leaves, traffic, steam.
6. **A beat hit**: one thing lands on a beat or on its word (a ding, a stamp, a counter tick, a shake).
7. **The lyric**, placed where the action leaves room, entering in a different way from the line before.

## 5. Effects: dense, but each one with a reason

Aim for one visible effect every one to two seconds, and never an effect that means nothing:

- **On hits**: a camera shake or punch, a flash, a ring or burst behind the thing that lands (`vfx.ring`, `vfx.pop`,
  `vfx.impact_star`), dust under a landing (`vfx.dust`), a poof where a thing vanishes (`vfx.puffs`), sparks from a
  short circuit (`vfx.sparks`), lightning for the outage (`vfx.bolt`), confetti on a win.
- **For things that move fast**: motion blur or stretch (`core.motion_blur`, `speed_stretch`), the arc of a swing
  (`vfx.swoosh`), a trail behind a thrown thing (`vfx.ribbon`), the world rushing past (`vfx.streaks`).
- **For a thing the viewer must look at**: a glint or a band of light across it (`vfx.glint`, `vfx.shine`), focus
  lines round it (`vfx.focus_lines`), a spotlight on it (`vfx.spotlight`).
- **For a place with weather or heat**: `vfx.rain`, `vfx.snow`, `vfx.smoke`, `vfx.fire` with `vfx.embers`. They count
  as the world moving (RULES, Motion), and they are already going on frame 1.
- **For screens and lights**: a glow that fades up, blinking lights, a ticker that rolls numbers.
- **For a digital break** (a screen fails, a signal drops, a beat in a synthwave or CRT film): a glitch on that
  one hit, never as a look, with `fx.glitch_hit(fr, t, hit)` in `post()` (bands shoved sideways and gone in 0.3 s; it is
  `fx.glitch_slices` with the strength and the seed of that hit) or `fx.rgb_split`.
- **Between places**: a seam on the bar line that belongs to the story (RULES, Motion): a flash for the payment
  going through, an iris opening from the thing that leads to the next place, a whip to where someone looks, a
  brush or leak to change the mood, colour panels for a new chapter, a clock wipe from a clock for time passing,
  a slide for "meanwhile, next door", a glitch only when a signal really breaks. Use at least four different seams in a two-minute film.
- **For type that is not a lyric** (a title card, a headline, a number, the one word of the joke): `motionkit/kinetic.py`.
  `slam` for one short word on the hit, `stack` for a poster that builds, `swap` for a list said in one slot,
  `typewriter` and `scramble` on screens, `tracking` for an opening title. Type arrives, rests and leaves; it does
  not keep moving while it is read.
- **The curve is part of the acting** (`motionkit/ease.py`): arrive on an `out_` curve, leave on an `in_` (and
  faster than you arrived), cross the screen on an `inout_`, never linear. `out_back` is friendly, `out_expo` is
  sharp, a `spring` is soft and alive, `out_bounce` is a dropped object and never a person. Things that travel move
  on an arc (`ease.arc`) or a route (`ease.Path`), not a straight line.
- **The whole frame, for a moment** (`fx.py` in `post()`, k eased from 0 and back): a `shockwave` or `zoom_blur`
  on the biggest hit of the song (once or twice a film, not every bar), `spot` or `tilt_shift` to say where to look,
  `grade` when the mood turns inside a shot, `letterbox` when it gets serious, `ripple` for a memory or heat,
  `mosaic` or `negative` for one beat of break. They bend lyrics too, so keep type out of their strongest second.
- **The camera is an actor** (`camera.py`): a slow push or pull on every shot is the floor. On top of it, by
  meaning: `crash` on the reveal, `follow` when a thing travels, `handheld` when it gets personal or tense, `roll`
  when something is wrong, `vertigo` for the moment of realisation (once a film), `orbit` to keep a long hold alive.
- **The whole picture swings on a hit** like a page in space, for a beat or two on a chorus hit (once per chorus at
  most). `CAM.project_on_hit(t)` is one line and the renderer does the rest: it moves in a little, so no edge shows, and
  the outer rim of the picture is out of frame at the peak. `CAM.swing(t)` with `fx.tilt(fr, *CAM.swing_at(t))` in
  `post()` crops nothing, and goes on past the edges as a mirror image: for a plain backdrop, not for one with words
  near the edge. Keep the angle under 0.25 with type on screen.
- **Feelings without a face change** (`vfx.emote`): one mark over a head on the word (`question`, `sweat`, `idea`,
  `anger`, `zzz`) reads faster than any expression at phone size. One at a time, and never on every line.
- **The pen explains** (`lines.py`): in an explainer, a line that draws itself is the narrator's finger. `circle_it`
  or `underline` the word as it is said, `callout` the part being named, wire a diagram one `connector` per sentence
  and only then let `pulse` run. A drawn line takes 0.4 to 0.8 s; start it on the beat before the word.
- **Things arrive, ask and go** (`moves.py`): nothing is simply there. Pick the entrance by what the thing is: a
  sign `swing`s, a note `unfold`s, a card `flip`s, a weight `drop`s, a badge `pop`s. Point with one `emphasis` on the
  word (`nod` yes, `shake` no, `tada` the win, `heartbeat` the worry), and take a thing away with the exit that fits
  (`fall` for what failed, `fly` for what shipped). One move per thing per moment; three at once is noise.
- **The finish** (`post`): a light vignette and grain hold the film together.

## 6. Check it as a viewer, then as an inspector

1. **Contact sheet** (`--sheet`): read it left to right with the lyrics in hand. Does every frame show a
   different picture? Is the running object growing? Where two neighbours look alike, change one.
2. **Strips** across each shot at its key words: is the prop visible when the word is sung?
3. **Full-size frames** of every shot: grounding (feet and objects on their surface), attachments (a hat on the
   head, a sign in both hands), containment (text inside its card, nothing over the frame edge), overlaps (type
   over a face, an awning across a chest), joins (no hairline of canvas).
4. **The kit's checks**: `python -m motionkit.storyboard` on the storyboard before you build, then `--check`,
   `--seams`, `python -m motionkit.pace` (where nothing lands for 5 s), then the render with its forensics. Fix
   every finding; a finding that is meant goes in `FORENSICS`, `HOLDS` or `QUIET` with a reason.
5. **An outside review** ([`REVIEW.md`](REVIEW.md)): a reviewer that did not write the film scores the storyboard
   before you build and the contact sheet before you render, out of 30. Below 22, or any score under 3, fix the
   weakest shots and review again.
6. **People with things** (desks, screens, held things): draw them with `motionkit.workdesk`, and look at every
   hand and every joint between objects in a 4x crop. Before you call a remark fixed, test it on the frame where it
   was seen. What we learned over many review rounds is in
   [`postmortems/2026-12-11-desk-reel-3d-order.md`](postmortems/2026-12-11-desk-reel-3d-order.md).
7. Say plainly that you have not watched or heard the result.

## 7. Flat by default

Draw flat unless the person asks for another finish: no outline, no offset drop shadow (`"shadow": [0, 0]`). Depth
comes from layers, overlaps and value (darker far, lighter near), and a soft contact shadow under feet and
objects keeps them on the ground. On a busy picture, lyrics read from a solid strip behind each row
(`lyrics.Block(..., style='band')`), not from a shadow. The hard offset shadow is an opt-in finish of the sticker
and midnight-pop looks.

## 8. When the kit falls short

Every film finds something the kit should have had: a prop drawn by hand, a place another film could use, a check
that would have caught a finding before the review did. Write each one in `films/<slug>/kit-notes.md` as you go
(what, which shot, why it would help another film). The reviewer's kit gaps go there too. After the film is
approved, move what is reusable into the kit (make-video skill, step 11), and for anything too big for this film,
write a proposal: a one-paragraph issue on the kit's repository, in neutral words, or a note for the person if you
cannot open issues.
