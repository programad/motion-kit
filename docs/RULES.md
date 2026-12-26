# The rules

Each one came from watching a render and not liking something. Rules marked **check** stop the render when
broken; the others are for whoever writes the film (you, or Claude).

## Motion
- **Make the source of a splash visible.** Start spray at the waterline and keep distant surf behind
  the actor. Check the first and last droplets against the shoulder and face. If the water source is hidden,
  let the wave itself carry the beat.
- **Frame 1 is the hook**: a full picture, already moving across the screen. No fade from black. **check**
- **Every delivered film opens and closes with a fade** (owner: "add the fade in the beginning of the video and the
  fade out in the end", and later "you keep forgetting"). A film that says nothing fades in over 0.5 s and out over
  1.5 s (`render.FADES`); `FADES = (in, out)` in the film changes the lengths, and `FADES = None` is only for a loop
  that must start and end on a full picture. The render adds the fades to the file after the checks and the forensics,
  picture and sound together, so the drawn frame 1 is still the hook, and the live preview shows them. The END check
  counts from the fade to black: a last title that lands too late for it needs a longer film, or a shorter fade. **check**
- **A shape that moves keeps its hand-drawn line.** The wobble of a hand-drawn brand is seeded with `core.grip(x, y)`,
  which changes slowly with the place; a seed rounded from the place gave a moving card a new outline every 7 px, up to
  30 times a second. **check** (`tests/`)
- **Draw every random number of an item before the item can be skipped.** Sparks, confetti and papers share one seeded
  generator; a number drawn after `continue` is not drawn when an item dies, so every later item gets another size or
  height and jumps for one frame. Take all of an item's numbers first, then decide to skip it (craft RANDOM check). **check**
- **A big thing that slides in is eased once and takes its time**: a panel, a page or a side bar that crosses a
  third of the screen eases over at least 0.45 s, and the drawing code uses the film's eased k as given (a second
  ease bunched `comic.panel`'s slide into four frames, which the render's forensics flag as a jump). Anything that
  slides in brings nothing past its own edge: clip a page whose background bleeds (the desk under a browser reaches
  300 px above it). **check** (forensics)
- **A number that gains a digit widens smoothly**: `widgets.count` eases its width, so a centred `9%` to `10%` does
  not shift in one frame. **check** (forensics)
- **A body part that pushes a thing moves with it**: a foot on a pedal, a finger on a button, a hand on a lever go
  down together, on the same curve, from the same moment; draw the limb from the thing's position, never the thing
  alone (owner: "the foot pressing the gas pedal was not moving, just the pedal").
- **On a moving road, roadside things travel**: a sign, a light or a billboard comes from the horizon and grows as it
  nears (`night-drive.roadside`), never sits still while the grid scrolls (owner: "the road sign starts static instead
  of coming from the horizon").
- **Nothing pops** in or out in one frame. Ease over at least 0.25 s (`core.MIN_EASE`).
- **Nothing in the kit pops either** (21 Dec: about sixty small pops were found in its own effects, words, moves, seams,
  finishes, looks and scenes). `python -m motionkit.steady` plays every one of them frame by frame and says what turns up
  or goes in one frame, and where; a new effect goes into its module's `cases()`. The usual causes: a count that is
  `int(n * k)`, a line that starts as a dot as wide as its pen, a letter shown at full size when its turn comes, a list
  whose later items move the earlier ones, a random choice made again when a number changes, and two things whose
  halves add up to a hole (fade the new one in over the old one, not both at once). **check**
- **A thing that comes on keeps its place from the first frame**: work out where everything will be at the end, then
  fade or grow each one there. A label that arrives last never pushes the others aside (`craftlooks.editorial_chart`).
- **A route on a map keeps to 0, 45 and 90 degrees**, and a station's name lies on no line, ring, other name or legend
  (`transit.Net`, its `check()`). When a name has no place, move the station; never shrink one name alone. Draw a map of
  your own: no real network's map, sign, line names or set of colours.
- **A technical drawing keeps a drafter's habits**: an extension line leaves a gap at the part, a value reads from below or
  from the right, parts that touch are hatched at different angles, a solid pin is not hatched, leaders never cross
  (`drafting.dimension`, `cut`, `leaders`). The numbers agree with each other and with the drawing's scale. Invent the
  thing: never copy a real patent.
- **No label on a chart lies on another, on a line, or past the edge**: names that end close together open up both ways
  and keep their order (`craftlooks.label_spots`); a callout takes what the chart returns and finds its own clear place
  (`annotate(..., clear_of=made)`); a number is printed whole, `1,234,567`, never `1.23457e+06`. **check** (`tests/test_looks.py`)
- **A thing lands ON its word or beat**, so it starts moving before it (`core.land`).
- **Sway, never bounce.** People move side to side, slowly. Nobody bobs on the beat. Props never dance.
- **No looped motion.** A move happens once; the world drifts.
- **The world carries the beat**: the backdrop, a glow, the camera. Not a character's height (`Track.pulse`).
- **A card or a word may pump on the beat, by choice** (`Track.pump`): it grows about 1 % and glows on the beat and
  settles in 0.3 s. Opt-in, one element at a time, never a character, and props still never dance (the default).
  Why and the alternatives: `docs/decisions.md`.
- **Acting comes from the principles, not from detail** (`core`): a big move winds up first (`anticipate`); a soft
  body flattens on impact and keeps its volume (`squash`, 0.1 to 0.2 on characters); loose parts swing after the
  body stops (`follow`: antennas, tails, hair, signs); parts of a group start one after another (`stagger`); a thing
  faster than about 1500 px a second is drawn blurred along its path (`motion_blur`) or stretched along it
  (`speed_stretch`). Squash is an impact, never a rhythm: it does not repeat on the beat.
- **A change of place is a seam, centred on its bar line** (`motionkit/transitions.py`, `SEAMS = {cut: tr.iris()}`).
  Pick the one that belongs to the story: an iris from the thing that opens the next place, a whip to the next
  thing looked at, a push into a screen, a match from a shape to the same shape, a mist or a flash for time passing.
  A plain cut is for action, or a smash cut on purpose. Lyrics and captions go in `overlay`, drawn after the seam.
  Review with `--seams`. The check stops a seam off its bar line (or listed in `OFFBEAT`). **check**
- **Never show the bare canvas** (two films in the open-source set lost a take to it): a camera move, a punch, a
  shake or a seam never shows the empty canvas at the edge, and two shapes that only touch (a wall and a floor, two
  clipped halves) never leave a hairline of it between them: run the one behind under the other. **check**
- **Nothing pops, checked on the file.** After the render, `motionkit.forensics` finds a part of the picture that
  changes in one frame and holds, or flashes for one frame, a jump, a frozen stretch, a dip, and sound more than
  20 ms off the song. A count, a light, a sticky note or a new line of a log arrives over a few frames (a dial in a
  scene eases each item in over its own stretch of the dial, never `int(n * dial)` items at once); a face changes
  expression over 0.2 s (`faces.acting`, `figure.expr_at`); a number rolls (`widgets.ticker`; `widgets.rolling` with a `$` or a `%`). A finding that is
  meant goes in `FORENSICS` with a reason. **check**
- **Look for pops before the preview, not after the render**: `python -m motionkit.forensics --draw film.py` draws the
  film small and finds them in a minute or two. A finding on an approved film is fixed in the code, never listed as
  "known": `FORENSICS` is only for what is meant (a camera flash, a card that turns edge-on), with the reason.
- **A colour swap is a pop too.** The file check reads red, green and blue as well as grey: a red tile that turns teal
  keeps its grey, and a whole wall changed colour in one frame unseen. In a pattern that scrolls, a tile's colour goes
  by the tile, never by its place on the screen.
- **A big thing swells in** (`core.swell`): a card, a speech bubble or a person covers half its way in one frame with
  `out_back` over 0.3 s, and on a sixth of the screen that is a flicker. Give it `swell` over 0.5 s, 0.7 s for a third
  of the screen, start a bubble at half its size while it fades in, and end it on the word it belongs to. A lyric word
  that slams in does the same: the wider it is, the earlier it sets off (`lyrics`, up to 0.4 s).
- **An overshoot never lifts a figure off its frame**: a bust that hops up in a photo or a window is drawn a little past
  its lower edge, or a strip of background flashes under it.
- **Things that wrap wrap outside the picture**: a wall that scrolls round is at least one tile wider than the screen
  and the tile, or its last column appears in one frame at the edge.
- **Ground that rises comes up as one sheet**: size a tuft by the field's own depth, never by the strip still in sight,
  which is near zero as it enters (grass taller than the picture covered a whole film for eleven frames).
- **A crowd that arrives fills its nearest places first**, so nobody walks through someone who already stands, and
  the order in which they are drawn never changes while they overlap.
- **The pops the file check found most often**, and their fix: a pose switched by name on a time test
  (`'cheer' if t > x else 'stand'`) jumps, so change pose with `figure.act_at`; a face switched the same way takes a
  plan (`faces.acting(ctx, ..., [(0, 'happy'), (hit, 'joy')], t)`); a karaoke word darkens over 0.2 s; a screen face that shows a
  picture (a sum, a map) cross-fades into it over 0.3 s instead of swapping; things set on a table or a shelf land
  one after another, each eased down from above, never all at once.
- **A hit has a contact** (`Track.contact`): a wind-up, a strike on the hit frame, a rebound; the light or the wave
  reaches far parts of the place later (`Track.ripple`), so the beat travels instead of everything flashing at once.
- **On twos is a choice for the whole film** (`ON = 2` or 3): the drawing steps, the camera, seams and finish stay
  smooth. Clay and paper looks; never a flat vector look.
- **The camera shakes sideways** and settles. It never jumps on every beat.
- **The world never freezes.** No stretch longer than 1.5 s in which nothing moves across the picture. While a card
  or a character rests, the world keeps going: dust, glints, clouds, grass, light (`motionkit.amb`, each group on its
  own speed so they never move together). A hold that is meant (a deadpan beat, the last chord) is listed in the film's
  `HOLDS` with a reason. **check**
- **One light per shot, and everything answers it** (`motionkit/light.py`). A shot that has a sun, a moon, a lamp or
  a window names it once as a `light.Light` (or takes it from `light.day(k)`), and its shadows (`light.cast`,
  `light.lit`), rim and shade, window light, rays and flare all take that light: a shadow never points toward its
  light, never stays the same length while the light sinks, and two things in one shot never throw shadows two ways.
  Never draw a shadow by eye beside these. `python -m motionkit.light` checks the direction and length of shadows,
  that the flare lies on the line from the light through the centre of the frame, that the rays do not flicker and
  that nothing is drawn at strength 0. **check**
- **Light comes up and goes down, it does not switch.** A lamp turns on with `light.warm_up`, fails with
  `light.dying`, breathes with `light.flicker` and pulses on hits with `light.beat`; the hour moves with
  `light.day(k)` eased over the shot. A flare fades as its light is covered (`light.covered`) or leaves the frame.
- **The paper and the ink take the hour too** (`motionkit/daynight.py`). A film that goes from day to night draws its
  type, cards and line art inside `daynight.at(tau)` and its places inside `daynight.at(tau, place=True)`, with the same
  number as `light.day`. At night the ink is a light line on dark paper. It turns in 0.016 of a day (a third of a second in a
  film that takes 20 s over the day) while the paper
  is a middle grey, when neither ink can be read: put a cut, or a moment with no words, there (`daynight.flipping`).
  Ink on paper keeps 4.5 to 1 at every other hour, in every style. Lamps and windows come on one after another
  (`daynight.lamp`), never together. **check** (`python -m motionkit.daynight`)
- **The sun and the moon are far lights.** `light.day()` returns `Light(far=True)`, and its cast shadows, long
  shadows, rims and window patches run parallel across the frame. A lamp is near, and its shadows fan out from it.
  Never cast the sun as a lamp. A rim lights only the silhouette's outer edge toward the light, never an edge that
  another part of the same shape stands in front of; the form shade runs to the shape's far edge and never prints a
  lit copy of a part inside it. A lamp in the dark leaves its own pool (full at the source, half at a quarter of its
  reach, nothing at its reach), and a dark room's corners stay dark. Anything held before a light dims it by how much
  of the disc it hides (`light.covered`), a drawing function or a cutout, at any render scale. To let light in
  through curtains, pass their gap as `window(..., opening=(x, y, w, h))`. **check** (parallel, rim, shade, fog, cover)
- **A liquid's level comes from its vessel's shape**, never a straight scale of height: use `liquid.Fill`, so a pour
  raises it by exactly what landed and a narrow neck rises faster. When a vessel tilts or moves, its surface stays
  level with the world, lags the move and settles; it never turns with the glass. A spill stops at the table's edge and
  drips off it, never runs past the edge into the air. Put drips and splashes on the beat with `liquid.drip_times` and
  `Pour.starts()`, not by eye. `python -m motionkit.liquid` checks the volume, the level, a drop's area, the slosh, the
  loops and the spill, each with its self-test. **check**
- **A splash stays in the vessel it lands in**: its crown, rings and drops use `Fill.splash`, `Fill.rings` or
  `drip(into=fill)`, never the bare `splash()`/`rings()` drawn over a vessel. **check**
- **Words on screen are true in the picture.** "The same amount in each" shows one source giving each the same
  measured amount (one jug stepping down one mark a pour), every label says the same number, and the line lands after
  the last pour, not over the first.
- **What hangs or blows is simulated, never keyed by eye**: a flag, a cape, a scarf, bunting, a rope, a sign on
  chains, a lamp on its cord. Use `motionkit/cloth.py`, so it lags when its anchor starts, swings on past a stop and
  settles, and never passes through its pole or the body that wears it. Wind comes from one seeded `cloth.Wind` per
  shot, with gusts on its clock; put a gust, a knock or a stop on the beat (`knocks=[(t, dv)]`, `gust(t, at)`). A
  looping thing takes `loop=L` and a wind with the same loop. `python -m motionkit.cloth` checks lengths, pins,
  settling, loops, a fresh process and passing through, each with its self-test. **check**
- **Frame people from their own anchors** (`framing.shot`), not from guessed numbers: headroom by size, the eyes on
  the upper third, lead room on the side a person looks, and the frame's bottom edge never on a joint line (chin,
  neck, waist, hem, knees, ankles). Keep the 180-degree line across a cut (cross it only with a shot that shows the
  camera crossing, `cross=True`); a shot and its reverse match in size (`zoom=` the other's zoom) with eye-lines that
  meet; a cut to the same person changes the size by a step or the angle by 30 degrees. Put the cut list in the
  film's `EXPECT` with `framing.expect`. **check**
- **A speech bubble never covers a face**: it sits beside the speaker on the side they look to, its tail stopping
  short of the mouth; an off-screen speaker's bubble sits at the edge on their side.
- **Effects drawn in the place swell with the camera**: rain or leaves drawn in the world are ten times their size
  in a close-up. Draw rain at the screen's own scale, and leave blown leaves out of close-ups.

## Timing

- **Time the lyrics and the cuts independently.** A singer can start a phrase before the picture changes
  and sustain it into the next shot. Use the recorded word times to build [lyric blocks](../motionkit/lyrics.py).
  Draw each block once over the composed picture. Inspect the first, middle and last transition frames with
  both casts visible. If the words cross a face, reserve a clear corner across the cut or move the cut.
  Keep the sung syllable aligned with its highlight.
- **Sound first.** Words and beats are measured, then the picture is placed on them.
- **Every word's time is measured, never guessed.** A song's aligner misses spoken lines (an intro, a voice
  interjection, an outro) and often lumps them into one long first token. Find their real start and end on a
  spectrogram (`ffmpeg -lavfi "atrim=a:b,showspectrumpic=..."`) or a vocals stem before you place a mouth or a
  lyric on them. A mouth that moves before the voice is the first thing a viewer notices (owner's review, 9 Dec:
  the first line's mouth moved and stopped before the voice came in).
- **Every cut is on a beat**, within 0.05 s, or listed in `OFFBEAT` with a reason. **check**
- **No typed seconds** for things that follow the sound: ask the track (`T.at('word')`, `T.beat_near(t)`).
- **Beats come from the waveform**, never from a BPM grid, and the map is checked by its fit, not by ear: its
  beats fit the song better than the same beats half a beat later (`motionkit.beats` warns otherwise). The hits must
  also not come 20 ms or more after the beats all through the song: maps made before 21 Dec 2026 run 24 to 28 ms early,
  and `--score` says so. Make such a map again when the film is changed. **check** (`python -m motionkit.beats --check`)
- **A drum stem gives the beats, the mix gives the bars**: with `--stem`, read both fit lines and the bar distance
  (`motionkit.beats` warns when a bar line is over 0.05 s from every stem beat), and look at three hits
  (`--strip out/hits.png`: the dot of each hit sits on its beat's line); `"onsets"` in beats.json says
  which map a film is on. **check** (`python -m motionkit.beats --check`)
- **Scene changes sit on bar lines** (`T.bar_near`); cuts inside a scene sit on beats. When a sung line starts
  on the pickup before the bar, a seam may turn the picture with the voice: list that cut in `OFFBEAT` with the
  reason, so the exception stays visible.
- **A sound cue is `(seconds, kind, dB)`** with a kind `sfx.py` can make, and the sound is mixed before any frame
  is drawn, so a bad cue never costs a render. **check**

## Layout and type
- **The last words land and hold.** Every word on the last frame is whole, still and at full strength for at least
  1.5 s before the end, or before the fade to black. Land the title by DUR - 1.5 s (minus the fade), or end the film
  later. (craft END check) **check**
- **Words never ride a seam.** A shot's heading and name chips are drawn in `overlay`, above the seams, with
  `transitions.words_alpha(SEAMS, t)`; otherwise they fade out before the seam and in after it. Two layers of words
  never cross-fade, and no push, whip, slide or spin carries words off the frame. (craft LABEL SEAM check) **check**
- **Allow space for the entire icon in a label.** Inside a shared badge, omit the icon's own backplate.
  Check the last digit with the widest icon state, including a mute slash, and the first letter at peak pulse.
- **Everything stays inside the safe area** (4 % margin) on every frame, unless it is in flight or drawn under
  `bleed()`. **check**
- **Flat by default** (owner, after a music video in which every shape cast a hard bottom-right shadow): no offset
  drop shadow unless the person picks a look that has one (sticker, midnight-pop); a soft contact shadow under feet
  and objects stays. Lyrics on a busy flat picture read from a strip behind each row (`lyrics` `style='band'`).
- **Lyrics never hide the action behind a plate** (owner: "the lyrics are appearing with a white background, and
  that's blocking the animation"). Over animation, set them as lettering: `style='outline'` (paper letters, a thick
  ink outline and a hard shadow, no box), so the picture shows round every letter. A strip (`'band'`) is for a flat,
  empty background only.
- **A word in a stamp, badge or label is centred on its own ink**, not on a guessed cap height (owner: "the word is
  not properly vertically centered in the stamp ... make sure all stamps are centered"); `widgets.stamp` measures
  the word's path, and `core.text_mid` centres any symbol on its ink (the $ eyes in a robot's mask: owner, "the
  money symbol in the robot's eyes should be centered in the black stripe"). Look at every stamp at full size.
- **A film is a story, not a slideshow**: every shot acts its line with a prop, a verb and a beat hit, and two
  shots in a row never look alike (`docs/CRAFT.md`).
- **Text lives in containers** that shrink it to fit (`text_box`, `text_lines`, `lyrics.Block`). Nobody types a
  font size and hopes.
- **Nobody types a baseline for a word in a container either** (owner, 21 Dec, on a film full of panels, tags and
  screens: "the text is not vertically centered like it should be, like stamps and other panels"). A size in the kit is
  the height of the capitals, so a baseline guessed as the middle plus a third of the size sits 14 % too high. One label
  goes through `craft.text_box`, rows through `craft.text_lines`, one symbol through `craft.text_mid`; in a drawing that
  must place the word itself, the baseline is the middle plus half the size, written once in one helper of the film.
- **Depth is layers, not detail** (`motionkit.depth`): far (p 0.2, hazed toward the sky and blurred), mid (p 0.5,
  two or three haze steps), the subject (p 1, the only crisp plane at full contrast), near framing that crosses a
  screen edge (p 1.4, darker and blurred). Under a moving camera each layer slides at its own speed. Shapes stay
  flat; only whole layers are blurred, inside the box they cover when possible (a blur is paid on every frame).
- **Flat by default, light lines at most.** Shapes are flat fills, or have a light line (up to 3 px). A heavy ink
  border with a hard shadow is one style's choice (sticker), never the default: a brand above 3 px must say
  `"bold_outline": true`, or `style.load` stops. **check**
- **Flat means no outline on objects at all** (owner, on a desk scene: "why so many things have heavy borders ...
  chair, desk, monitor, keyboard, mug ... didn't we decide on going towards flat art direction"): a flat brand sets
  `"outline": 0` and keeps no manner that adds one. Parts that met only at an ink line (fingers, a mug on a hand,
  paper on paper) are told apart by a darker shade of their own colour or a contrasting fill, not by a line.
- **Never squash a rigid thing to fake a view** (owner: "That newspaper is squished ... Everything looks squished
  ... When squishing is the solution, maybe we should try different angles instead"). A newspaper, a slide, a door,
  a card keeps its real proportions in every frame: no scale on one axis to fake a page lying down, a door swinging
  or a card flipping. Show it from an angle where it reads at full shape (held up to camera, shot from above), or
  move it instead (a slide slides in, a round vault door rolls along its rail). Squash and stretch stays for soft
  bodies only.
- **A thing in a title shot must read as that thing at a glance** (owner, on a samba float drawn as a box on
  wheels: "Is this a bus or something? ... It's very unclear"): give it the features that name it (a carnival float:
  feather fans, a fringe skirt that hides the chassis, bunting, its school's name), not a generic box.
- **Clothes never share the background's colour** (owner: "the reporter pants. It's red, and the background of the
  news channel is red as well. Hard to see"): pick each outfit against the set it stands in.
- **A shape with parts is one outline** (owner's review of a song video): a speech bubble's tail, a character's
  ear or a sign's arrow is drawn in the same path as the body, never as a second sub-path laid over it. Where two
  sub-paths overlap, the fill rule can punch a hole, and the tail cuts a gap into the body. Draw one closed outline
  (along the body's edge, out to the tip, back), or two `look.block` calls, the part first and the body over it.
- **Text stays inside what holds it** (owner's review: a typed prompt ran out of a phone). Words drawn on a
  screen, a card, a bubble, a key or a sign are fitted to that thing (`fit_size`, two lines, or fewer messages),
  and drawn inside `with core.inside(ctx, x, y, w, h, 'phone screen'):`. Text cut by a `core.clip` edge counts
  too. The safe check reports anything that pokes out. **check**
- **Everything stands on something, and is held by what wears it** (owner's review: a sign floating over the
  ground, a mayor's sash around the trousers). Posts, legs, feet and wheels reach the floor's y, read from the same
  number that draws the floor; a thing on a table touches the table top. A sash, a chain, a crown or a prop in a hand
  is placed from the rig's joints (`r.screen('shL')`, `'hipR'`, `'headC'`, `'handR'`), never from guessed numbers,
  and a sash ends at the waist, not at the hip joint (that is below the shirt). Check each shot on a frame at full
  size, close to every contact.
- **A thing stands on its surface, in back-to-front order** (owner's review: mugs with no handle floating over a
  table, the saucer drawn in front of the cup). Draw what is behind first: the saucer, then the handle, then the
  cup. A mug is `widgets.mug(ctx, x, y, h)` with y the table top it stands on; a table seen from the front gets a
  top surface the mug's foot sits inside, not on its far edge line.
  What goes INTO something (a message into a bin, a coin into a jar) falls into its mouth and on behind its front
  wall: draw the opening, then the falling things, then the front wall and rim over them (owner's review: messages
  fell in front of a bin instead of into it).
- **A hand stays on its side of the body** (owner's review: a hand on the hip jumped in front of the man for a
  second, then back). A forearm close to the body's depth flips layer as the body sways; push it clearly behind or
  in front (`armR=dict(flex=-22, ...)` for a hand behind the hip) and check `figure.arm_depths` over the shot.
- **Fire burns in front of what it burns** (owner's review: flames behind a counter did not read as flames).
- **Nothing sits on top of the words.** A lyric line, a stamp or a label never covers a face, a hand, another
  label or the thing the line names; move it to an empty part of the picture, or dim the busy part behind it.
  Same-colour words never sit on a same-colour field (pink words on a pink half vanish).
- **Read it at phone size.** If a label is not readable on the contact sheet, it is too small.
- **One brand file.** A film uses colour names (`'primary'`, `BRAND.sky`), never hex codes: every colour of its
  type, cards and scenes is named in `brand.json`. A drawing of a thing (a goat in `cast.py`) may keep that thing's
  own colours as defaults.
- **A hand-drawn look is one switch**, never a film's own wobble: `"hand"` in `brand.json` (or `with core.hand():`
  for one part) makes every `look.block`, `look.ink` and line of type wobble a little and boil 8 to 12 times a
  second, with the colour slipping off its line; `fx.paper` in `post()` lays one sheet of paper under it all. Keep
  type readable: it gets half the wobble.
- **The finish is a style's, not a shot's whim** (`motionkit/fx.py` in `post()`): `glow` for neon, screens and
  sparks (strong on dark pictures); `scanlines` for a retro screen; `halftone` for newsprint and comics; `riso` for a
  two- or three-ink print, its registration kicked apart on a hit (ease the kick out, never on every beat); `paper`
  under a hand-drawn look. Pick the finish with the style and keep it for the whole film.
- **A line's last word stays on screen** at least 0.4 s before the cut that ends its shot
  (`lyrics.check(blocks, cuts=...)`): hold the shot a beat longer, or land the word early (up to 0.2 s). **check**
- **Word timings are checked for slips** before any shot is placed: `T.slips()` lists onsets closer than 0.08 s and
  words far shorter than their letters suggest.
- **Every character has a glyph.** A character the font cannot draw comes out as a box or a question mark; the
  safe check lists it with its code point and the font. Use words instead of symbols (OK, not a check mark). **check**
- **A lyric never covers a face.** Give each shot's line the region its cast leaves free; when two regions in a
  row are taken, move the line before it, not the face. Look at the shot's frame at full size, not only the sheet.
- **An entrance does not cover the word before it.** `slam` starts a word at 2.3x its size, so in a long line it
  lies over its neighbour for a quarter second; keep it for a short first line (a title, one word).
- **Lyrics move.** A line never sits where the line before it sat, and three lines in a row never arrive the
  same way (`lyrics.check`). **check**
- **Plan the lyric columns before the shots.** Two places that alternate (a left and a right column, or a top and a
  bottom band) pass the check; a third line in the same column fails it, and moving it later fights the picture.
  Give each shot the column its action leaves free: the character stands on the other side. Cut on the beat at or
  before a line's first word, so the line never starts in one shot and ends in the next.
- **A camera push ends on a rest frame.** The last frame of a push is checked like any still: a prop or a label
  that sat near the edge of the scene's own framing ends past the safe area when the film pushes in or leans. Keep
  props a margin inside the framing they are shot in (the desk's mugs cluster round their anchor), and keep a lyric
  region inside the safe area too (top band from y 84). **check**
- **What a clip or a lens crops is checked as it is seen.** A picture inside a panel or a clip counts only where it
  shows; the magnified copy inside `widgets.lens` is not checked again (the picture under the glass is). Words cut by
  a clip still count. **check**
- **A caption over busy text sits on a dimmed patch.** When a lyric has to cross a page full of words (a browser, a
  feed), dim that part of the page first, so the two texts never read as one ("IA ABRE O").
- **Nothing passes over or behind a thing of its own colour.** In a look without outlines two cream shapes become
  one: a cream rocket on a cream card was three loose bits, a cream hand on a cream cheek hid an eye, and loose cream
  paper ate the cream letters in front of it (One User, found at full size on 25 Dec 2026, after approval). Give the
  mover another brand colour (`rocket(body='soft')`), put a hand where the surface is another colour (his hood, not his
  face), and make what flies behind words clearly darker than the words. Look for it on a 3 x 3 sheet at 640 px a frame.
- **Labels that land one after another keep a gap at rest.** A counter pill and a header pill, two bubbles, a badge
  under a number's comma: look at the last frame of each shot, when everything has landed, with the longest value.

- **Words in a container keep their room, and nothing in it overlaps.** Draw what goes on a card or a bubble under
  `with look.card(...):` / `with look.bubble(...):` (or `core.inside`): the check fails words nearer its edge than
  `core.ROOM_PAD` (14 px, less for small print) and two things in it that overlap unless one holds the other (a label on
  its pill). Lay a card out from its padding: a pill, then the title after a gap, then the body (owner, 14 Dec, on a PR
  card whose pill ran over its title: "make sure the texts inside containers ... are not invading other contents of
  the container, and they are not touching the borders. They have some padding."). **check**
- **An app-screen piece holds its words**: in every state of its move, `python -m motionkit.widgets --check` reports
  words that poke out of their card, crowd its edge or overlap other words, and anything drawn outside the box the
  piece returns. A new piece joins the `APP` table with its states and strip. **check**

## Characters

### Rigged mascots are soft and borderless (owner, 18 Dec 2026)
- Owner, on the first rigged mascot: "that mascot is terrible and full of hard borders. That's not how Rive
  mascots work." A rigged mascot (`motionkit.rig`, `examples/mascot-lab`) has **no ink outline**: its form comes
  from a darker shade crescent, a highlight and a lighter belly (or a radial gradient for the soft look), its
  parts read by tone (arms a step darker than the body), big glossy eyes, nub limbs, head and body as one shape.
- It moves like a Rive character: the body jiggles after a landing (an underdamped follow on the squash), arms,
  ears and tufts trail the move, eyes lead a look and the head and body follow, eases overshoot (`'elastic'`,
  `'bouncy'` in `rig.keys`).
- Second remark, same day, on a mascot with gradients, a highlight blob and long tube arms: "still terrible".
  What passed our own eye next: **one flat round body with one thin shade band along its base** (no gradient, no
  highlight blob), eyes set low and close (white with a big pupil, or plain glossy dots), a small mouth, stub
  arms tucked against the body a tone darker, small feet half under the body, and a part that swings (long ears,
  a tuft). Offer several candidates on one line-up before polishing one (`examples/mascot-lab`, "The cast").
- **Captions, labels and rig overlays are guides** (owner: "we need a way to disable those guidance
  affordances"): draw them through `cv.guides(...)`; the web player hides them unless its Guides box is ticked.
- Look at soft mascots before drawing one: the Rive runtime's own sample files (see `docs/MASCOT-RIG.md`).
- Third remark, same day, on the four flat mascots: "I don't like how their arms are just hanging in different
  colors in front of their bodies. We need to try more complex mascots... fine tune all the angles, positions,
  animations, cycles." So: **an arm is the body's own colour and belongs to it**: it starts inside the shoulder, sits
  beside or behind the body at rest, and comes in front only when the hand comes forward, where a soft contact
  shade (never a second colour, never a line) separates it. A different colour on a limb means something real: a
  sock, a sleeve, skin below a sleeve.
- Fourth remark, same day, on the ball-and-tube puppets: "still terrible. We need more complex shapes. Right now
  you're just using ellipses... I still see too many things changing a layer position, and it's very abrupt, very
  violent... sometimes it's flickering... merging shapes, shape shifting." Three rules:
  - **The paint order of a character never changes between frames.** No sorting by depth (limbs on `motionkit.anatomy` are the
    exception: they are compared point by point, which cannot flip; see the twenty-first remark). A part that can be in
    front or behind (an arm, a tail, a snout, a scarf) is drawn behind and again in front with an opacity that
    follows its depth, and its rest pose must be decided (fully behind or fully in front, never half). Rive itself
    can only key draw order as a hard switch; its artists hide the switch, we dissolve it.
  - **Forms of one colour are ONE outline** (`puppet.merge`): the union, with the inward corners where forms meet
    filled by a curve. Ears flow into the head, arms and tail into the body. No stack of separate ellipses.
  - **Silhouettes are designed and they morph with the view**: a head outline with its front and side shapes
    (`head_shape`), flat designed shapes standing in space (`puppet.plate`: ears, spikes, a chest tuft), a face that
    is a region of the head and closes against its edge as the head turns (`Blob.patch`). A bare ellipse is a
    placeholder, not a design.
  - The check: `python examples/mascot-lab/lab.py --pops` draws every frame of every clip and fails on any frame
    where a solid blob changes at once (a flipped layer, a part that appears, a pose that jumps). Run it before any
    preview. It found three real pops on its first run.
- Fifth remark (19 Dec), after real Rive and Lottie mascots were taken apart: "still too simple... The Rive mascots
  have hundreds of parts. We need to achieve the same level of quality." Rules:
  - **A mascot is a drawing first.** It is drawn as an illustrator draws it, shape by shape with `drawn.pen`
    (vertices with a corner radius), one view at a time, before any rig: about a hundred shapes or more (count
    them: `Art.count()`), slab and wedge forms with a straight side against a curved one, big uneven eyes, a mouth
    that is a large dark shape, shading as a clipped darker shape, small marks (tufts, dots, stripes, a highlight),
    and a prop in its hands. Generated balls and tubes (`puppet`) are for a stand-in or a turntable, not for the
    mascot the film is about.
  - **The rig is small**: a layer tree with pivots, two soft arms, outlines redrawn per key (mouth shapes, blink,
    breath) and morphed. Life comes from big poses (lean the body 15 to 25 degrees, arms out, a readable black
    silhouette), a dip and an overshoot into each pose, and parts that trail (ears, scarf, what sits on the head).
  - **Nothing jumps and nothing is too quick to read**: `lab.py --pops` now draws the half frame too. A change that
    does not split in two is a pop; a move that changes more than `FAST_AREA` in one frame is too violent. A beat
    accent lands over a few frames (never `exp(-t)` from the beat itself); a blink eases shut and open.
- Sixth remark (19 Dec), on the first drawn mascot: "a little bit better. The parts of his body look a little bit
  disconnected from each other... Make them look like one thing, one organic thing with clothes, glasses,
  accessories." How Rive does it was read in its runtime source and sample files (every layer of a body is bound
  to the same bones; clothes and details are clipped by the body). Rules:
  - **One animal, one skin.** Everything in the skin colour (body, head, ears, arms, paws, feet, tufts) is painted
    as ONE outline with the inward corners filled (`art.skin(colour)`, shapes marked `skin=`). No limb is a
    separate sausage with its own dark edge: an arm's shade falls only on the body (it is clipped by it).
  - **A body bends, it does not hinge.** A lean is mostly `bend` along the spine (`art.bend(part, base, top)`),
    a little `rot`. Everything drawn on the body bends with it and what hangs from it rides the spine.
  - **Clothes are cut by the body.** A garment is drawn larger than the body and clipped by the body's outline
    (`clip='body'`), so its edge IS the body's edge at every pose; glasses and hats are children of the head.
    What is worn is a tag (`tag=`, the pose's `wear`), not a second drawing.
- Seventh remark (19 Dec): "create like a framework where I can ask for a mascot and an AI would be able to create
  any kind of animal or cute kid or person, any kind of mascot... including vehicles... tons of presets on body
  parts... a fully animatable 2D character that can lip sync, talk, rotate any direction without losing his body
  shapes, and wear clothes, accessories". Rules:
  - **A mascot is a spec.** A new mascot is a short dict of presets built by `motionkit.presets` (`build` for a
    walker, `vehicle` for a roller), not new drawing code. A part the presets lack becomes a new preset.
  - **Every character keeps one contract** (`motionkit.character`): parts `body`, `head`, `eye_l/r`, `pupil_l/r`,
    a shape named `mouth`; keys `blink`, `happy`, `sad`, `open`, `wide`, `round`, `breath`; one skin; a body that
    bends. So `standard_poses`, `say` (lip sync), `travel` and a head `turn`/`nod` work on any of them, and a
    vehicle is a character too (`kind='roller'`, wheels, a stiff neck).
  - **`character.audit(ch)` must return nothing** before a mascot is shown (100 shapes or more, the contract,
    uneven eyes, hands that reach in every standard pose). Fix the spec, never the audit.
  - **A head turns without a second drawing**: the face parts slide across the head by their depth and squash
    toward its edge; the head's outline does not change.
  - The written procedure for an agent is `.claude/skills/make-mascot/SKILL.md`.
- Eighth remark (19 Dec): "Cars have eyes on the side? Also need all of them to demonstrate all capabilities
  including all sides, expressions, more details more refinement... more mascots more animals more humans". Rules:
  - **A vehicle's eyes are its windscreen and its mouth is its grille.** A face is never painted on the side of
    a vehicle. A vehicle is a box (`art.box`: a side, a nose, a tail) and stands at a three-quarter view so the
    face and the wheels both show.
  - **Every mascot turns all the way round from its one drawing** (the pose's `yaw`): what is drawn on a head or a
    body lies on a surface (`art.surface`, `art.on`) and wraps round it, a snout stands out in profile, hair and
    clothes cover the back. A new preset part says how it lies (`front`, `back`, `outline`, `attach`).
  - **A cast is shown whole**: for every mascot the sheets show every side, every named expression
    (`character.EXPRESSIONS`, `character.express`) and the standard poses
    (`python examples/mascot-lab/crew.py out/crew`), before a clip is made.
- Ninth remark (19 Dec): "add all the animals in a zoo as mascots... make them work on all positions, all
  situations, all animations with accessories and everything else. Create a standard test for every single mascot,
  and if you find any bugs, fix the bug in the underlying framework". Rules:
  - **Every mascot passes the standard test before anyone sees it**:
    `python -m motionkit.mascot_test <cast file>` plays one routine on each (stand, turn all the way round, the
    standard poses turned both ways, every expression, talk and look, travel, bends) and fails on a face seen from
    behind, feet off the floor, a part flung away, or anything that pops in one frame.
  - **A fault the test finds is fixed in the kit** (`drawn`, `character`, `presets`), never in the one mascot's
    spec, never by loosening the test, and never by leaving that mascot out.
  - **What sticks out ahead goes behind the form when the mascot turns away** (a muzzle, a trunk, a cap's brim:
    `vis='side'`); it does not fade in the air. A tail joins the skin with no filled corner (`skin='free'`), and
    an arm's join is filled only where it meets the body, so a gap opens little by little.
- Tenth remark (19 Dec): "as they turn, the mouth keeps facing the camera and it vanishes too late when they're
  almost turned around... go frame by frame, checking the problems and applying fixes". Rules:
  - **A muzzle, a beak, a trunk and a cap's brim are forms, not stickers** (`art.on(..., 'attach',
    scale='round', r=, deep=, forms=)`): the form narrows to its depth in profile, what is drawn on it (mouth,
    nostrils, whiskers) wraps round it and is seen from the side, the nose sits on its tip (`sub='tip'`), and all
    of it is out of sight when the head has turned about 140 degrees away.
  - **The standard test checks it**: in profile the mouth is narrower than from the front and lies on the side the
    head faces; at 140 degrees it is not seen.
  - **A turn is reviewed frame by frame**: every mascot drawn at twelve facings in a row, looked at, before a clip.
- Eleventh remark (19 Dec): "there are still some bugs in the mouth shape when they turn. Maybe we need to deform
  the shape so they can turn better and don't appear at the wrong moment". Rules:
  - **A mouth is deformed onto the form it lies on, never sliced and never faded**: on a snout its far half slides
    to the snout's edge and stops there, its near half runs back along the side, so a profile shows the mouth from
    the side (`drawn._wrap`, `scale='round'`).
  - **What is drawn on a face stays inside the face**: a mouth, an eye, a brow or a mark is clipped to its snout or
    to the skin's outline, so nothing hangs in the air beside a head that is narrower than its surface.
  - **Nothing turns see-through to leave**: a part that goes behind the head is covered by the head.
  - **Mouths are reviewed close up**: heads at 40 to 120 degrees, mouth closed and open, before a clip.
- Twelfth remark (19 Dec): "the shadow below the head is showing the shadow of the arm that is on the other side of
  the body when they are turning", "the entire arm that is supposed to be on the other side of the body is appearing
  on this side, the camera side. That is totally wrong", "the elephant fangs are disappearing as the elephant
  turns", "some muzzles don't have the correct shape considering each animal". Rules:
  - **The far arm is behind the body**: shoulders are on the SIDES of a body (`on=dict(phi=±78)`), and an arm whose
    shoulder has gone round the far side is painted only where it sticks out past the body, with its hand, its
    sleeve and its shade (`drawn._near`). Front and back show two arms, a side shows one. Checked by
    `mascot_test` at eight facings.
  - **A part goes behind an edge, it is never seen through**: an arm or a snout on its way to the far side is wiped
    at the edge of the body (`drawn._cover`), never drawn half clear over it. Other tools do the same thing in
    one step: in Rive "Draw Order cannot be interpolated", so the order is switched while the part is hidden.
  - **What stands out of a head stays on through the turn**: a tusk is a part of its own on the side of the head
    (`vis='side'`), not a mark on the face that turns away with it. Checked by `mascot_test`.
  - **A muzzle has its animal's shape**: `muzzle` is one of slab, round, pointed (fox, wolf), wide (hippo), long
    (crocodile, with teeth), disc (pig), beak, bill (duck), hook (parrot, owl, toucan), trunk; `snout` says how far
    THIS animal's stands out. A new animal picks its kind before anything else on the face.
  - **What is on the back is in front from behind**: wings and a snail's house are painted twice, behind everything
    and once more over the body (`add(near=True)`), and the second copy shows only while that side faces the lens,
    coming in over the body's edge.
  - **A snout has a profile drawing too**: what other tools do with a drawing per view, the kit does with `side=`
    on the snout's form (how its top and bottom run from root to tip, and a drop for a hook), blended in as the
    head turns; the mouth, the teeth and the nose follow it.
  - **A small animal is still a full mascot**: wings (`back='wings'|'beewings'`), a snail's house (`back='house'`),
    a snake's coil (`tail='coil'`), feelers, wing cases (`clothes=('elytra',)`), rings, `arms=False` and
    `feet='none'` are preset parts, and a mascot without arms or feet passes the same standard test.
- Thirteenth remark (19 Dec): "I was expecting different shapes of animals, not just the same build. They're all
  humanoids... a real slug, a real bee... a real bird, like an owl, with wings... the face kit, it's getting good,
  but the rest of the body need way more variation". Rules:
  - **An animal has its own body plan, not the upright build with other paint**: the plan is a preset like any
    other part. `rear` puts a long body behind a raised chest: `slug` (also a snail, with `back='house'`),
    `segments` (caterpillar), `snake`, `abdomen` (bee, butterfly, dragonfly, ant), `haunch` (four legs: a barrel,
    hind legs, a tail). A bird has `arms='wings'`, `feet='talon'`, `tail='feathers'`. A flyer has `feet='dangle'`
    and is off the ground. The face kit (eyes, brows, mouth, snout, expressions, lip sync) is the same on all.
  - **A long body is seen from its side**: a mascot with a `rear` rests at a three-quarter view (`yaw` in the spec,
    kept in `ch.rest`), and the long body shortens as the animal turns to the lens (`scale='trail'`), so a front
    view is never a long body squashed flat.
  - **Every body plan passes the standard test**; a flyer's floor rule is its own (it hangs between 0.15 and 1.2
    of its hover height, `ch.hover`), every other mascot still stands on the floor.
  - **A pose handed out is the caller's own**: `drawn.act` returns a copy, so a film that writes a yaw into the
    pose it got cannot change a mascot's rest pose (that made a whole cast spin; the self-test now checks it).
- Fourteenth remark (19 Dec): "Still terrible. They all look like having human faces... We are just like repeating
  the same face on all of them. That breaks the immersion of the character. Some of them have muzzles and different
  features on their faces." Rules:
  - **A mascot's face is its animal's anatomy, never a shared face**: the same eyes, brows and mouth on every head
    make people in costumes. An owl is a facial disc, iris eyes with no white and a hooked beak; a bee is two dark
    glossy eyes, feelers and small jaws; a snail has its eyes at the tips of stalks. No eyebrows or lips on an
    animal that has none: ear tufts, feelers, stalks and lids do the acting.
  - **A hero mascot is its own drawing**: placed by hand with `drawn.pen` in one view, as in a Rive file
    (`examples/mascot-lab/critters.py`). Only the tools underneath are shared: parts, keys, the one skin, the bend,
    followers, blinks, lip sync (`critters.Critter`, `critters.talk`). The preset kit (`presets.build`) stays for
    crowds and children, not for a story's main animals.
  - **Quality before number**: no new species until the ones on the table are approved by the owner.
- Fifteenth remark (19 Dec): "a good start, but they have lots of problems... Make them turn their heads, dance,
  sing, and everything." Rules:
  - **A hand-drawn mascot turns its head by sliding its face**: what is on the face moves across the head by its
    depth and is squashed as it nears the edge (`critters.turned`, a table per mascot), and the animal adds its own
    way of looking (`critters.look`: an owl swivels, a bee tips its head, a snail swings its neck and stalks).
  - **A dance is written per body** (`critters.dance`): an owl bobs and flaps, a bee loops in the air and wags, a
    snail rocks its neck and its stalks. One beat, three different moves; never one humanoid dance for all.
  - **A closed eye is a drawn eye**: a lid that shuts carries a dark arc, never a flat disc of lid colour. A beak
    that opens stays one beak: the dark inside reaches from the upper half to the lower one.
  - **A value that starts at the first bar starts from where that bar begins**, eased in from the first frame
    (the pop check found a jump at the first bar of the song).
- Sixteenth remark (19 Dec): "the bee is not turning the head in all directions. She's always facing the camera.
  And sometimes her mouth is misaligned with her face, her eyes. The owl feet sometimes look disconnected from the
  body, and the slug eye thing... sometimes appear disconnected from the body when the body is behind the shell."
  Rules:
  - **A mascot is ONE piece in every pose**: nothing floats off it. `critters.check` paints every pose, look and
    dance move of every hand-drawn mascot and counts its pieces (`critters.pieces`); the count must be 1. It runs
    with `python examples/mascot-lab/critters.py`, before any clip.
  - **A round head turns as a ball** (`critters.sphere`): every face part has its angle round the head, slides by
    the sine of the turn and thins by its cosine, and is cut at the head's edge (`clip='head'`). Eyes and mouth use
    the one rule, so they cannot drift apart; the far eye goes behind the head in profile.
  - **Feet hang on legs**: a foot that is its own part has a leg painted behind the body, so a body that rises or
    a foot that lifts never leaves a gap.
  - **What the animal carries is painted before the animal** when its neck can pass in front of it: a snail's
    house is behind its neck and its eye stalks, which are never cut by it.
- Seventeenth remark (19 Dec): "keep improving all the mechanism, all the framework. I want to see better shapes,
  better mascots, better insect abdomens, everything." Rules:
  - **Travel is written per body** (`critters.travel`): an owl hops (a crouch, a leap with open wings, a landing),
    a bee flies a wavy line and banks into it, a snail reaches out with its front and its tail catches up. Never
    one walk cycle for all.
  - **A shadow stays on the ground**: what leaves the ground moves its body, feet and tail, never its root, and a
    flyer drawn higher is raised in its pose, not on the stage.
  - **A head turn can be read**: the head takes longer than the body to swing (0.8 s for a wide turn); the pop
    check flags a turn that is too fast. A face part that reaches the head's edge shortens as it leaves.
  - **Each traveller has its lane**: mascots that cross a stage do not pass through each other.
- Eighteenth remark (19 Dec): "The bee is rotating her head around, and the head is almost facing her own body...
  the owl is not rotating her body to walk around. We need to make all the characters be able to rotate in all
  directions. And also, the slug eyes are merging. We should use their merging technique for limbs, not for those
  eye antennas." Rules:
  - **A head turns only as far as its neck** (`critters.NECK`, applied in `critters.look`): a head never faces into
    its own body. A film asks for a look; the mascot clamps it.
  - **A mascot faces every direction with its whole body** (`critters.face(name, pose, yaw, head)`): it turns its
    body to where it walks. A round mascot's one drawing turns all the way (belly, wings, feet, tail and face ride
    round the body). A mascot drawn from the side faces right or left and passes through the turn head first
    (`critters.around`); a true front or back view of it is a second drawing, not a squash.
  - **The merged skin is for limbs on a body**: arms, feet, ears and tufts join the body's outline. Thin parts that
    stand apart (eye stalks, feelers, antennae) are their own shapes, so two that come close stay two.
- Nineteenth remark (19 Dec): "everything is still too terrible. You're not doing enough effort to fix all the
  aspects of the animation on all the mascots... You're not studying Rive well enough." The study was done on
  Rive's own character files, played in Rive's runtime and read key by key (docs/MASCOT-RIG.md, round 18). Rules:
  - **A mascot is animated with keys, not formulas** (`motionkit.timeline`): poses a few frames apart on many
    channels (`Clip`), each eased with a cubic curve, played on layers that mix (`Show`): a base loop, a shift of
    weight, a look, a blink, a mouth. A change of loop is a crossfade of 0.1 to 0.4 s, never a cut.
  - **Nothing moves in step** (`Clip.stagger`, `critters.ORDER`): a part takes the beat a few frames after the part
    it hangs on (2 to 14 frames at 60 fps), so the beat runs out through the body.
  - **A mascot that stands still is still moving**: at least 12 channels on 8 parts at 4 different delays; a dance
    at least 16 channels at 6 delays with a squash on the beat. `critters.alive_enough` measures it with
    `timeline.measure`, the same measure used on Rive's files, and `critters.check` fails without it.
  - **A change of pose is acted** (`critters.acted`): the face first, a small move away before the move
    (anticipation), an arrival a touch past the pose, a settle, the loose parts last.
  - **What is thrown follows a parabola** (curves `rise`, `fall`, `land`): a hop leaves fast, hangs, lands at its
    fastest and sinks into a squash at the speed it arrived with. A landing that stops dead reads as a pop.
  - **A blink is three beats**: shut in about 8 frames, held shut 8, open in 10 and a little wider than normal
    before it settles (`timeline.blink`); at uneven gaps, now and then twice, and always when the head turns.
  - **The eyes lead**: a look moves the pupils first, the head 5 frames later, the body 11 (`timeline.glances`).
  - **A mouth is a mix of drawn shapes** (`critters.talk`): open, round and wide, whose shares never add up to
    more than one, so every mix lies between drawn shapes. One shape that only opens is not lip sync.
  - **A turned head changes its outline**: narrower from the side, ear tufts in line in profile and on the other
    sides from behind (a key that mirrors the tuft), a tail that points away from where the animal faces and shows
    over its back from behind.
- Twentieth remark (19 Dec, with a screenshot of the owl in profile): "Why does the owl still look boxy? And her
  beak is not protruding from her head, and the feet is totally wrong, totally disattached, not attached to her
  body... The bee is the best one at this moment, but we can improve, especially the layers and the slug. The
  antennas with his eyes looks not connected to his body at the bottom. We need to merge them somehow, or maybe
  just place the pivot point lower." Rules, each one a check in `critters.drawn_right`:
  - **A round animal has no straight side** (`critters._cage`): its body and its head are outlines round a cage of
    points, never a rectangle with rounded corners. An outline may fill at most 0.84 of its bounding box (a circle
    fills 0.785, the old owl's boxes 0.89), from every side.
  - **A drawing that turns has a second drawing of what the turn changes** (keys `bside_*`, `hside_*`, `beak_*`,
    `feet_*`; `critters._sides` makes the pair for facing right and left). Sliding the front drawing round a ball
    is not a profile: the outline of body and head, the beak and the toes are redrawn from the side, and `face`
    blends them in by the turn.
  - **What stands off the head stands out of its outline in profile**: the owl's beak reaches at least 40 units
    past the head and more than half of it lies outside it. From the front it casts a small shadow on the face.
  - **Feet stand under the body from every side**: placed where the legs are (either side of the body's middle),
    not on its surface, so in profile both are under it; each leg reaches into the body; toes point where the
    animal faces. The foot that is behind is painted behind (the toes exist twice in the paint order; `face`
    shows one copy).
  - **A thin part is rooted well inside what it grows from** (the snail's eye stalks: 14 units or more inside the
    head in every pose), and is painted as ONE outline with it, in a merge of its own (`group=`), so the corner
    where it leaves is a curve. Two thin parts never share a merge: they must stay two.
  - **Layers say what is in front**: a form in front is painted after everything drawn on the form behind it (the
    bee's thorax over the abdomen's plates); a far limb is a paler solid colour, never see-through; a veil of shade
    over dark and light plates is dark, never the light colour; a hand is painted after the head it waves before.
- Improvement pass on the owl, the bee and the snail (21 Dec 2026). Rules, checked by `critters.every_side`, the pop
  check and `motionkit.turn`:
  - **An animal has a real front and a real back.** Never turn a long one by mirroring or squashing its side
    drawing: give its body a place in space (`motionkit.turn`: rings, balls, slabs) and draw the marks on it. From
    every 15 degrees it is a body, at least 0.45 as wide as it is high.
  - **What changes from behind to in front does it little by little**: a second copy of the layer, clipped by
    `turn.nearer`. Never a sorted order, never a switch in one frame.
  - **A direction is a number until the last step**: a pose, a look, a dance only add to `yaw` and `gaze`; the drawing for
    that direction is worked out once, at the end (`Critter.pose`).
  - **A thing on a form leaves at the form's edge**: an eye goes out of sight at the rim of the head, never in the
    middle of a cheek; the near eye stays well inside the head in profile (24 units or more).
  - **A far limb goes behind the body, it does not shrink**; two ears that line up in profile stay two (each has a
    merge of its own with the head) and sweep back from the face.
  - **Turn first, then go**: an animal faces where it travels, and turns back to us when it arrives. A stop at
    each eighth is held long enough to read.
  - **A landing gives at the speed it arrived with** (`critters.SINK`); a squash that starts from zero reads as a snap.
- Twenty-first remark (21 Dec, with a screenshot of the owl turned away): "better than before. I still see some problems where
  some layers that should be behind appear in the front. Like for example, the owl's leg... find a way to make this work for
  any kind of anatomy, animal, shape, how many legs, how many wings. It shouldn't matter." Rules:
  - **What is nearest is what is seen**, at every point of the picture. A limb of an animal that turns is a form in space
    on `motionkit.anatomy` (tube, plate, spot), never a layer with an order of its own, whatever its kind and however many
    there are. No exception written for one leg of one animal. **check** (`anatomy.wrong_layers`, in `critters.py --check`
    and `beasts.py --check`, from every side, in poses and on the move)
  - **A leg starts inside the body and its foot stands under it**, from every side. **check** (`critters.drawn_right`)
  - **A thing keeps its size as the animal turns** (the owner: the beak "looks like a growing when it reaches the side view"):
    a beak is one form in space, so its longest view is at most 1.35 times its shortest, and it still stands out in
    profile. **check** (`critters.drawn_right`)
  - **The eye on the side it turns to is the last to go**: it narrows, moves to the edge of the head and leaves there; the near
    eye is never wider than it is from the front. **check** (`critters.drawn_right`)
  - **A new animal starts grown** (`anatomy.grown`, `examples/mascot-lab/beasts.py`): its forms first, all the way round and
    walking, and only then a hand-drawn body over them.
  - **One page, one sound**: a player stops what it plays when another clip is picked, while one loads and when the page is
    out of sight ("the music never stops until it finishes"). **check** (`rig.check`)
- Twenty-second remarks (25 Dec, on a troupe of seven grown characters, `examples/mascot-lab/troupe.py`): "limbs look
  disconnected from body"; "some mascots are composed of very simple shapes, need more detail"; and on pink cheeks: "we are
  probably exaggerating... do we really need that, or just in some specific mascots or situations?" Rules:
  - **A limb grows out of a mass of the body**: an arm's root sits inside a round shoulder (`troupe.shoulders`, a yoke
    whose kids are the arms), a leg's inside the hip. An arm that starts beside a narrow torso reads as stuck on.
    The owner, next: "The arm sockets look like balls." So the shoulder is a **slope**, not a ball: one form as thick as
    the chest at the neck and as thin as the arm at its end, the arm's root at the end's centre (`troupe.shoulders`,
    `troupe.shoulder_at`). Nothing round may stick out past the line from the neck to the arm.
  - **A grown character is dressed before it is shown**: fur, stripes, stitches and toes drawn on its forms
    (`troupe.strokes`), tufts, claws, soles and laces, a collar, a strap, a print. Bare balls and tubes read as a test.
  - **Blush is an expression, not a face**: none at rest; only in the few actions that mean it (laugh, cheer, shy).
    **check** (`troupe.py --check`)
  - **A preview page shows that it is loading** (how much of the clip has arrived) and stays light: record it at 24 fps
    (`LAB_FPS=24`) when it is heavy.
- **A mascot is judged as a whole character from every side, not as a front-view blob**: head, torso, limbs with
  elbows and knees, and what makes it that animal (snout, tail, ears, spikes, hair, clothes). Build it on
  `motionkit.puppet` (posed in 3D, drawn flat) and review three sheets before any clip: eight angles standing and
  in mid step, feelings with the head turned, body poses at three-quarter and side
  (`python examples/mascot-lab/cast.py out/cast`). A cycle (walk, run) is one function that must be right at every
  turn; show it on a turntable.

### Read a group scene at phone size

Before committing to a layout, put a real performer in the smallest seat and another in the largest close-up.
Use [figure.person](../motionkit/figure.py) for the people and [robots.screen_face](../motionkit/robots.py)
for a digital face. Make one test strip with the wide shot, a reaction and the next wide shot. Cover the labels.

- For a handoff, keep the seat and one personal cue fixed. Give all replacements a shared piece of hardware.
  A viewer should be able to say who took over and which seat changed, even when the colours are hidden.
- If two clues tell different parts of the story, show them in order. Give the new role the first close-up
  and the familiar identifying detail the second. Inspect the preceding wide shot for an early giveaway.
- To break a run of similar grids, let the group's actions converge on the speaker. Match the number of
  hands, pointers or microphones to the number of other participants, then show the speaker's reaction.
- For a reflection, mirror the seat, the pose and the point of contact with the floor as one group.
  Clip the group to the glass. Draw the rim and a highlight above it. Compare the last direct pose with
  the first reflected pose, including which foot carries the weight.

### Keep one drawing style through the gag (owner review, 12 Dec 2026)

When a cast sheet is approved, compare the actual live poses with the sheet. Check the opening wide shot,
the solo, the group reaction and any photograph inside the scene. Route each through the same drawing
function. Keep the physical comedy and camera timing when changing artwork. A microphone meter can help
check timing in development, but it cannot stand in for a performance in the review player.
If the background swallows a flat character, outline its combined silhouette once. Keep the internal
shapes and proportions intact. Recheck the hands against the title and the eyes against photo badges.

Before animating a supporting role, put the lead, the supporting character standing, and the hardest action pose
side by side at phone size. Cover the words. A viewer should be able to pick out the same character in the new
pose and see that both performers belong to the same film. A detailed costumed lead cutting to a stick figure
doing push-ups fails this test, even if its timing and anatomy are correct.

- Reuse the face, costume, limb thickness, glove and shoe drawing functions through cutaways and inserts.
  Keep the same palette, line weight relative to body size, shadow treatment and perspective. Change the pose
  by moving the contact points. Draw the new angle with the same components.
- Inspect approach, lowest point, extension and release. Pin palms and toe supports in a push-up. For a bench
  press, derive both wrists and the underside of the load from one moving line. Check it clears the head.
  Trace each visible hand or fin across a cut. Give the existing limb the prop.
- Include a muted side-by-side check in the film review. Inspect where scale changes, especially a character
  going from a tiny label to a close-up. Record one identifying detail surviving that cut. Frame bounds and
  audio sync checks alone cannot catch a change of drawing style.
- **Separate overlapping arms and torso locally.** Use a fine, tapered curve in a darker skin tone where
  the arm touches the belly. End it where the shapes separate and keep the outside silhouette clean.
- **Carry the character's style through the grip.** In flat artwork, separate the fingers with slim gaps
  showing the held object. Check shared drawing helpers for strokes and shadows that only appear on hands.
- **Check the silhouette against the ground at playback size.** Check both legs and feet against the sand
  and contact shadow in the widest shot. Keep the skin palette consistent in close shots and avatars.
- **A figure drawn inside an ink outline is never cut flat** (owner, on the thumbnail: "why his hands are cutting"):
  `comic.inked` grows its box when the drawing reaches the edge; still give raised arms room (about 1.4 x the height
  above the feet).
- **Pivot the head at the top of the neck.** Keep the neck planted through a tilt. Let the eyes lead a turn,
  ease into the reaction and hold it. Check the listening pose for an accidental loop of rocking or bobbing.
- **A character can enjoy the song**: on a slow song, a slow sideways head sway that lands on the beats
  (`figure.groove(t, t0, t1, T.beats)` into `tilt=`, about 5 degrees, every two beats) with the eyes shut
  (`expr='enjoy'`), for one moment of the film, not all of it (owner: "swinging his head ... very slow, very
  smooth, not too much ... closed eyes, like enjoying the song"). Never up and down on the beat.
- **A mascot comes from the builder** (`motionkit.mascots.mascot`), not from a new drawing in every `cast.py`: a body
  from `SHAPES`, a face from `faces`, a gesture by name. Its attach points (face, shoulders, hips, top, crown) are
  MEASURED on the body's path (`mascots.attach`), so a limb, a hat or a scarf lands on the body of every shape; a new
  shape is one path function and one `SHAPES` entry, and `python -m motionkit.mascots out/mascots.png` fails an attach
  point that is off the body, a hand beyond its arm's reach, and a hand over the mouth. **check**
- **A hand on the face stays off the mouth, and an arm is long enough for its gestures.** 'think' puts the hand
  beside the chin on the arm's own side, 'facepalm' over the eyes, a clap meets under the mouth; the arm's length is
  taken from the farthest of those points, and a long arm rests bent with its hand above the ground (the first sheet
  had hands lying on the ground line and claps over the mouth).
- **Front-on walkers keep a gap between the feet.** A walk seen from the front crosses its legs unless each foot
  keeps to its own side (`FOOT_GAP`) and the stride is short; the phase still comes from the distance walked
  (`walk=`), and the same command fails a planted foot that drifts 0.5 px a frame. **check**
- **Mirror with a real flip.** `core.at` never scales below zero, so `sx=-1` draws nothing but a hairline; a
  left-facing character flips with `ctx.scale(-s, s)` (`facing=-1`), and the sheet shows left-facing ones.
- **A hand always comes with its arm.** To show hands over a prop held in front of the body (a box, a sign), draw
  the person, then the prop, then `figure.arms_over(ctx, draw, rig)`: the forearm from the elbow comes back with each
  hand. A box carried in front rests on the hands, which hold its bottom edge. Never redraw hands alone in a round
  clip: they float on the prop with no arm (owner, 14 Dec: "Some hands are disconnected from arms."); `motionkit.sense`
  fails a film that does. **check**
- **A hand that holds a thing is on it.** A mascot's `reach_to` is the grip point of the prop (a flagpole, a sign
  stick), and the prop pivots on that point when it sways, so the hand never floats beside it; the check fails a
  hand that stops short of its `reach_to` by more than half a hand, which happens when the point is beyond the arm
  (owner, 14 Dec: "The AI hand is not touching the flagpole."). **check**
- **Two characters that touch share ONE point.** A high-five or a hand-over is aimed at a point both arms can reach
  (`mascots.meet`), each hand stops a palm short of it so the mittens meet edge to edge, and a prop changes hands only
  while they touch; the sheet prints the gap and the command fails a gap over 1 px. Standing too far apart shows as a
  gap, so place the pair by `mascots.reach_of`. A hat sits at the first height wide enough to carry it and is tall
  enough to cover a pointed top (a cap perched on the tip of a drop on the first sheet). **check**
- **A character is tried in every style before it lands.** Drawn on every `styles/` brand, the first mascots
  lost their limbs on every dark background (ink lines on a dark page) and the cloud showed its five circles in
  every line manner (blueprint, chalk, interface). Lines that stand outside a body take `mascots.line_col()` (the
  paper colour where the ink would vanish), and a body is ONE closed outline (`_bumps`), never a pile of
  overlapping shapes. `python -m motionkit.mascots out/mascots.png` writes `-styles.png`: look at it.
- **What a mascot wears or grows is placed from its measured points and cut by its body.** Tops (`top=`: tuft,
  sprout, ears, horns) stand on the measured top or crown; marks (`mark=`: belly, spots, stripes) are clipped by the
  body's own path, so none can stand off it; the face slides only as far as both eyes stay on the body (`turn=`,
  the limit is measured per shape and checked). An emote rises above a hat instead of sitting in it.
- **Mascots run, enter and carry by name too.** `run=` px gives a run with planted feet (both in the air between
  steps, the body level, checked like the walk); `drop_in` lands ON its time and `pop_in` grows out of the ground
  point, both with squash and never a one-frame appearance; a thing carried overhead rests on `hand_l` and `hand_r`
  ('hold_up'), a thing pushed stands against `hand_r` ('push') and moves by what the feet walk; 'dance' is a
  side-to-side sway with the arms trading places, never a bounce.
- **A film's mascot is defined once and reviewed on its own sheet.** `BLOOP = mascots.Mascot(shape=..., color=...,
  top=..., mark=..., acc=...)` in the film's `cast.py`, drawn with `BLOOP(ctx, x, y, s, expr, gesture, t=t)` in
  every shot, and `BLOOP.sheet('out/mascot.png')` before the first shot: every expression, every gesture, the walk,
  a jump, facing left, asleep, five sizes down to 50 px and two of them meeting. The first such sheet showed a
  scarf tail hanging under the body and an emote inside the sprout: both are fixed in the builder, not in a film.
- **A crowd has no twins and stands on the ground.** `mascots.crowd` picks different mascots (no shape and colour
  twice, neighbours differ in both: checked), puts the back row smaller and only a little higher, in the gaps of
  the front row (a back row lifted clear of the front one floated in the air on the first sheet), and raises a
  cheer as a wave through the crowd, eased, with nobody bouncing. `look_to=` turns every eye to one point.
- **Look at a character at twice its film size before it lands.** The contact sheets passed; close-ups at 290 px
  showed a facepalm whose forearm ran across the smile (the elbow now goes out to the side: a pose can set its own
  elbow, `ebx`, `eby`), headphones and a cape in the body's own colour (what a mascot wears now takes a darker
  shade when its colour equals the body's), and sitting hands lying on the feet.
- **A mascot's words come from its anchors.** `mascots.say` grows a bubble out of the point above the head (above
  a hat or a tuft, never through it), opens it toward the middle of the picture, keeps it inside the frame and fits
  the words (`core.inside`, so the containment check sees it); `mascots.sign` rests a card on `hand_l` and `hand_r`
  of 'hold_up', tilts with them, is sized by the mascot's `s` and grows in with `k` once the hands are up (sized by
  the gap between the hands, it filled the picture while the arms were still rising). An expression may be a plan
  too (`expr=[(0, 'surprised'), (1.1, 'joy')]`, eased by `faces.acting`).
- **A mascot that peeks holds the edge.** `mascots.peek` raises it from behind a line (a card's top, a wall), cuts
  away everything under the line and lays both mittens over the edge, in front of it; draw the thing it hides
  behind first (drawn after, the card covered the hands on the first sheet).
- **A hand swings round its shoulder, and the check counts pixels per frame.** Blending two hand positions in a
  straight line drags the hand past the shoulder, and the elbow whips round in one frame (92 px on the first
  check); `mascots.blend` turns each hand about its own shoulder, the elbow's bend swings through straight instead
  of flipping, arms that will cross the body are drawn in front from the first frame of the move, and a sitting
  mascot's legs leave from its sides so no limb changes layer on the way. The command plays every gesture after
  every other at 60 fps and fails a hand or an elbow that moves more than 24 px in one frame. **check**
- **A gesture change is a blend of hand positions** (`mascots.gesture_at`, 0.45 s), never a swap of poses; a jump is
  ONE arc with a crouch before and a squash after (`mascots.jump`), never a loop; legless bodies `scoot` with a lean.
- **A mascot's hand goes round the head, never across the face.** Between two gestures a hand swings about its own
  shoulder the short way, unless that way crosses the eyes and the mouth (`mascots.face_zone`); then it takes the long
  way, and between two places at the face it travels round the head. The command plays every gesture after every
  other on every shape and fails a hand in the face and any hand, elbow, foot or head that jumps in one frame. **check**
- **A mascot has weight.** The front walk sinks as a foot lands, rises over the planted leg, leans over that foot and
  rolls the other (`walk_measure` fails a walk without bounce or weight shift); a jump takes its arms from
  `mascots.jump_arms` (back in the crouch, up after the body, down late) and a scoot its stretch from
  `mascots.scoot_squash` (the volume stays); a sitting mascot shows its soles and rests its hands beside the body.
  A look round is `mascots.turn_to`: the eyes go first, the face follows.
- **A mascot that dances takes its beats from the track** (`mascots.groove(t, t0, t1, T.beats, bars=T.bars)`): a
  bounce ON each beat, a sway on the bar, accents on named hits, eased in and out, feet planted
  (`groove_measure`). Never a sine on a clock. **check**
- **A limb belongs to a body**: an arm or a leg in a close-up runs from a body in the shot or from beyond the frame's
  edge (its sleeve crosses the edge), and its hand reaches what it works (the knob, the button), never a bar that ends
  mid-frame (owner: "the arm is connected to nothing").
- **A prop makes sense where it is**: a driver keeps both hands on the wheel; a screen they read sits in a mount on the
  dash, not a laptop on the wheel (owner: "he's holding a laptop behind the wheel. That makes no sense").
- **A character is a function** with a menu of named expressions. A shot never draws an eye.
- **One size per character**, written down, the same in every shot.
- **People are drawn by the figure rig** (`motionkit.figure.person`), never by hand: one skeleton with human joint
  limits (elbows and knees bend one way only), feet planted on the ground while walking (`walk`, no vertical bob),
  gestures eased in with `act_at`, turns over at least 0.3 s (`turn_yaw`), expressions eased (`expr_at`). The whole
  cast shares one size unit: px per head unit is set once per shot from the tallest (`height_of`). Always pass `t=`.
- **A person standing still is alive, never bobbing** (the measure of Rive's character files, brought to people on
  21 Dec: a base loop, a look and a blink on their own layers). With `t=`, `person()` breathes (the shoulders lift, the
  body stays where it is), blinks at uneven gaps (shut in 8 frames, open in 10) and now and then looks to one side and
  back: the eyes first, the head 5 frames later, the trunk 11. Two people never blink together, even with one seed.
  `blinks=False` is for a face that must hold (asleep, a wink, a stare). `figure.idle(t, seed)` gives the same numbers
  to a character of your own. **check** (`idle_report`)
- **A change of pose runs through the body, part after part.** `figure.act_at(style, [(0, 'stand'), (1.2, 'wave')], t)`:
  the head goes first, then the trunk and the legs, the upper arm, the forearm and the hand, a few frames apart; an
  arm in the air draws back a touch, goes a little past and settles, and the trunk and the head give with it (over to
  the other side before the hand leaves, back as it settles: under a still trunk the arm is a crank); an arm that lands on the body or on a thing lands
  softly; an arm on a long way goes round by the side, never through the chest or the face. A plain `blend()` moves
  every joint in step and stops them all on one frame, which reads as a machine: keep it for mixing two poses by a
  number. **check** (`act_report`: no part jumps, no hand crosses the face, no joint past its limit, no arm through
  the trunk, for every pair of everyday poses on several builds)
- **A blend is exact at both ends.** `blend(a, b, 0)` is a and `blend(a, b, 1)` is b, whole: lifted shoulders, a foot put
  on a spot, a reach, the shape of a hand. (It used to drop what only one of the two poses said, so the pose jumped on
  the frame the film swapped the blend for the real one.) **check**
- **Draw shorts with one continuous waistband.** Keep the split between the legs at the lower hem only.
  On swim shorts, anchor the drawstring to eyelets in the band and leave room between the ends and the print.
- **Hips follow the body, not one template.** Below the waist the body runs straight into the legs (`"hips": 1.0`,
  most men) or a little fuller (1.08 to 1.1, most women); the legs stand under the hips, and a trouser leg hangs
  straight from the seat. Body types come from `pop_variant` (shoulders, chest, arms, legs, waist, belly, height):
  the cast has a very strong, a very skinny, an athletic and a heavy build beside the others.
  `python -m motionkit.figure out/figures.png` draws every build to scale and fails one that widens below the waist. **check**
- **Every face mark turns with the head.** Eyes, brows, blush, sweat, tears and the mouth are each placed by their own
  angle on the head (`az`) and fade as they go round the side, so nothing stays painted on the cheek while the eyes
  turn away. The same command draws `-turns.png` (each build from profile to profile) and fails a turn where one step
  changes the head far more than the others (`turn_report`, over `TURN_MAX`), through the back too. **check**
- **A head from the side is its own drawing, not the front slid round a ball** (the lesson of the mascots' profiles,
  brought to people on 21 Dec). In profile the nose stands out of the outline and is one line with the forehead and
  the lip, the eye is a narrow shape set back from the edge, the mouth is cut by the face's front edge, the glasses
  show one lens and the arm to the ear, a beard wraps the jaw. `figure.head_outline` and the `side=` drawings blend
  in with the turn. **check** (`face_drawing_report`)
- **Nothing on a head is see-through in a turn.** An eye, a lens, a brow or a mouth gets narrower and goes behind the
  edge; it never fades while it is still in view. The far eye and its brow go out over the face's edge as they narrow
  (`eye_x`): drawn thinner and thinner in place they ended as a scratch inside the cheek. The far lens of a pair of
  glasses stands out past the nose, narrow and solid, until it is gone. Hair that comes into view from behind (hanging hair, a ponytail, a
  bun) comes round the head's edge (`back_clip`), it does not appear over the face like a ghost. An eye is there in
  every frame until the turn hides it, a shut one too. A hat's brim lies over the hair, with no line of hair above it.
  Look at a new hairstyle or hat at every 15 degrees, all the way round, at four times its size. **check**
- **Faces act from the menu, all of it tested.** `EXPR` holds 23 expressions (neutral to love: wink, smug, nervous,
  skeptical, disgusted, crying, sleepy and more), drawn on every build in `-faces.png`. A new expression is a new
  `EXPR` entry built with `_face(...)`, and it appears on that sheet before a film uses it.
- **Raised brows open the eyes.** An almond or hooded eye loses its resting lid as the brows go up, and its lid line
  fades, so 'surprised' never reads as sleepy; surprised brows rise nearly level (a lifted lid line read as a second,
  slanted brow: doubtful, not surprised; frame checks of the emotion reel, 9 Dec).
- **A gesture never covers the face or the words.** A person on the right of the picture gestures with the outer arm
  (`figure.mirror(pose)`): across the body, a wave rose into the label and a point covered the mouth.
- **Check the whole neckline in motion.** Follow the shoulder slope with the lapels, cover the upper arm
  with the sleeve and tuck the knot under both collar points. Inspect the edges at the extremes of a nod.
- **Shoulders slope, collars hug the neck, sleeves follow the arm.** From the collar the shirt's top runs down to
  the shoulder (`TRAP`), never level with a corner (a box with a head on it); the collar sits close around the neck
  (`COLLAR`), with no shirt standing up around it; the arm's cap tops out at the shoulder line (`SHOULDER_TOP`); a
  short sleeve rides up toward the shoulder as the arm lifts. A sleeve is round only over the top of the shoulder and
  square on the arm (owner's review, 9 Dec: "sleeves are usually square, even on cartoons"): the round cap is only the half of the
  ball toward the shoulder, so on a short sleeve it can never reach past the hem and round it off (owner's review, 9 Dec:
  "why his sleeves are still rounded?"); the shoulder stays round
  at every arm angle, and only the end of the sleeve is square (owner's review, 9 Dec: "the shoulders should still be
  round. The square part should be the end of the sleeve, not the beginning of the shoulder"); a short sleeve flares
  a little to a straight hem (`SLEEVE_FLARE`), and a cuff is cut square.
  The arm is joined to the torso by a web in the torso's colour (`figure.shoulder_fill`): it fills the armpit of a
  raised arm and runs the shoulder line straight onto the round cap, and a hanging arm's cap tops out level with the
  shoulder line, never above it (`figure.cap_drop`) (owner's review, 9 Dec: "the shoulders look detached from the
  torso, specially on armpits when arms are raised"; "the shoulder rounded part is passing the shoulder").
  With the arms up, the web also takes in the torso's own side an arm's width down (a broad chest stood out past the
  joint in corners on the strong build), the cap stays centred near the joint and a short sleeve hangs slimmer, so
  no ball stands beside the head (owner's review, 9 Dec: "fine tune the situations for arms up for all the body
  shapes"). Check every build with the arms up at several angles before a sleeve or torso change lands.
- **A pose never leaves a hand at the body's own depth.** A forearm sorted near depth 0 flips in front of the body
  and back as the idle sway leans it, so a hand on the hip sits clearly behind it (`contra`, flex -30). Before a
  pose lands, check that `figure.arm_depths` keeps its sign through a lean of -6 to 6 in the front view (found in a
  song film, 9 Dec).
- **A named pose reads in every view.** An arm reaching toward the camera foreshortens onto the head: the crouch's
  forward arms looked like hands up in a front view ("arms look broken", 9 Dec), and a point at the camera put the
  hand on the face. The crouch reaches for the knees, a point is aimed across the picture at the person's yaw
  (`figure.aim_point`, called by `person`; a film that builds a pose with `named` passes `yaw=`), and the figure
  check fails any pose outside `HANDS_UP` that puts a hand over the face at a yaw from 0 to 180 (`pose_report`).
- **A period figure is known by its hat and its clothes** (owner's review, 9 Dec, on a period aviator). Hats are kit
  parts (`hat='panama'|'bowler'|'top'` on `person` or the style), drawn as a body of revolution seen from a little
  above, so they sit the same at every yaw; the hair is cut at the band so nothing stands beside the crown. A suit
  takes a tall starched collar with `collar='high'`: a band with flat ends round the neck, never a limb with round ends
  (that drew a white disc behind the jaw, "neck is in a weird place"), and the shirt's front fills the neckline.
  A brim's whole top face is one shape under the crown (two halves let the background through). Check a new hat on the outfit sheet from every side.
- **An arm sits outside the belly.** The upper arm's middle and the elbow stay clear of the torso's own shape (belly
  included): `Rig.clear_abd` opens the arm out until both clear, so a shrug on a round build keeps its elbows at the
  belly's side, not in it (owner's review, 9 Dec: "elbow invading belly on the fat guy?"). A loose top's sleeve is
  wider than the arm (`BULK`: hoodie, sweater, jacket), so it never looks thin or pinned on at the shoulder.
  A sleeve, and a bare arm under a short one, is one 3D tube (`figure.tube`): the outline round two circles across
  the bone, so its ends stay flat cuts at every angle, an even oval seen end-on, with no dark opening ring, no ball
  standing out at the joint and no pointed hem corner; its start is the round shoulder ball alone; the bare arm
  starts at the hem, never inside the sleeve where its muscle stood out as crescents (owner's review, 9 Dec: "a
  circle in or out and a pointy sleeve end"). Check an arm pointing at the camera in a full-size frame crop, not
  only on the sheet.
  Ears are a little larger than a sticker face's (owner's review, 9 Dec). `-arms.png` shows seven arm positions
  from four angles on three builds.
- **Clothes are chosen from a wardrobe, and a sleeve is one colour.** `outfit=` in a style (or `pop_variant`):
  tee, tank, longsleeve, sweater, hoodie, layered (a short-sleeved tee over a long sleeve), open-shirt (open over a
  tee), jacket (open over a tee, a zip, ribbed cuffs and hem) and suit (a jacket over the hips, lapels, a shirt and
  tie in a V that closes at the button, shirt cuffs; the tie is the palette's `tie`); the layer underneath is the
  palette's `under`. A sash of office is `sash=True` (or a dict over `figure.SASH`: the stripe colours, the gold,
  the shoulder) on any outfit: it runs from the right shoulder, over it and down the back, across the chest to the
  left hip, in the torso's layer so the arms pass in front, and ends in a rosette with a short gold fringe (owner's
  review, 9 Dec: "fix the mayor ribbons definitively ... That might become a motion kit option ... Maybe we also
  need suits"). It lies on the top of the shoulder, so its top is painted again over the arm on that side and a
  raised arm never covers it; the rosette, two striped tails and the fringe hang past the body's outline, because a
  sash is not the clothes (owner's review, 9 Dec: "The ribbon is going below his shoulder pivot ... We need to pass
  in front of the arm"; "the ribbon needs to trespass a little bit his body shape"). It starts close to the neck, on
  the slope from the collar where its inner edge clears the neck (never over it: "they are all invading the
  neck"), and runs straight to the far hip joint, its breadth fixed in head units (`width`), with
  the town's arms on the chest (`crest`): started out on the shoulder it bent round it ("the ribbon makes a terrible
  curve on the shoulder ... a little bit larger ... closer to the neck"). Never draw a sash in a film: a flat bar
  stopped mid-chest and poked past the shoulder.
- **A suit's jacket covers the seat, and nothing from below shows above a top's hem.** The jacket hangs straight
  from the hips to its hem (`SUIT_DROP`); the legs are clipped to below the hem (`figure.hem_line`), so a leg's round
  top sorted over the torso in a turn never stands up over the shirt (owner's review, 9 Dec: "shouldn't suits be a
  little bit longer?"; "circular elements ... trespassing the pants and going up the shirt"). A belly is round from
  the side, a cosine bump, never a point ("his belly, when looking sideways, too pointy").
  A long sleeve is the top's own colour from the shoulder to the cuff (owner's review, 9 Dec: "why long sleeves
  have two colors?"): a forearm crossing the body reads by its contact shadow all round, never by a second colour.
  Every piece on the torso sits on its surface, so it turns with the body. `-outfits.png` shows every outfit from
  four angles and in three arm positions. A cast mixes them.
- **Facial hair is a choice too, and it never covers the mouth.** `facial=` in a face: stubble, mustache, goatee,
  beard, long-beard (`beard=True` still means a full beard). It is placed round the mouth the way the mouth is, so it
  turns with the head, and drawn under the mouth, so every expression and viseme stays on top; a long beard hangs
  over the chest and swings after the head. `-facial.png` shows each kind with expressions, speech mouths and a turn.
- **Hair has volume and moves.** `quiff` lifts hair above the forehead and past the skull's outline (a styled cut),
  turning with the head. Hanging hair (ponytail, long, bob, locs) swings after the head moves and settles
  (`swing_at`, a damped spring on the head's speed): with `t=` it comes by itself; a film that turns a head with
  `turn_yaw` passes `swing=figure.swing_at(lambda u: turn_yaw(u, ...), t)`. `-hair.png` shows it frame by frame.
- **Draw temple hair along the skull.** Taper it into the sideburns and keep its color consistent with
  the rest of the hair. At avatar size, check for shapes that read as earmuffs and background objects
  that appear to grow out of the head.
- **Check the hair silhouette at playback size.** Keep highlights inside the curls. A broad stripe or
  projecting wedge can read as a hat brim.
- **Hair grows from the head, in designed shapes, never loose ellipses** (owner's review, 9 Dec: "they're just
  ellipses, and some of them doesn't even look attached to the head"). A piece behind the head starts inside the
  skull's outline and is drawn behind it (a bun, a ponytail's root, locs from the crown); a piece in front is a
  drawn shape: a quiff is a swept lock from the hairline to the crown, a ponytail a tapered S-shaped lock with a tie
  band, locs tapered ropes with twist bands, curly hair and an afro one scalloped outline with curl marks, a bun a
  wound knot, long hair ending in soft locks. Lines on hair use `hair_mark` (lighter on dark hair). `-hair.png`
  turns every hairstyle from the side, past the front, to the back.
- **Hair is chosen, not defaulted to a fringe.** A fringe (bangs) is one option: `fringe=False` opens the forehead
  with a parting (`part=0` middle, `part=35` side). Styles: short, spiky, curly, bob, long, bun, ponytail, mullet,
  locs, afro, buzz, bald; colours from `figure.HAIR` (natural and dyed). A cast mixes them.
- **Hair covers the sides of the head.** From the front, every style but bald and the mullet shows hair down the
  sides of the head past the temples to a sideburn in front of the ear (`sideburn=` sets how low), at the same
  height however high the front hairline sits (owner, 11 Dec: "some of the characters have the side part of their
  heads without hair ... no hair on the sides at all"). The hairline drops from the temple, about 36 degrees round
  the head: a drop kept just before the ear lands in the last few pixels of the outline in a front view and reads
  as a shaved undercut. `python -m motionkit.figure` fails a head with bare skin beside the temple from the front
  or a little turned (`side_hair_report`) and draws every head at six angles in `-heads.png`. **check**
- **The cast looks like the world.** It holds Black, East Asian, South Asian, white, Latin and mixed people, of every
  build and age, drawn on the same design with no feature exaggerated for an ethnicity: only skin, hair, build and
  clothes differ. A film's crowd is never all one skin tone or all one hair style.
- **People from different backgrounds look different, never caricatured.** Skin and hair alone left an East Asian
  and a white character looking identical side by side (owner's review). Each face picks its own features from the
  same kit: `eyeShape` (`EYE_SHAPES`: round, almond, monolid, hooded; always clearly open, never a slit or a closed
  line), `browArch` and `browW` (straight or arched, thin or thick), `cheek` (cheekbones), `jaw`, the nose
  (`noseSize`, `noseW`, `noseP` for how far it stands out, `bridge`, `nostrils`), `lips` (fuller lips) and
  `freckles`. Mix them across the whole cast, not only for one group, and keep every feature within the range the
  design already uses. `-pairs.png` puts two people side by side from three angles to judge it.
- **Every skin tone reads on every scene.** The eyes, mouth and brows are deepened toward black when they would
  sink into a dark skin (`face_ink`); `python -m motionkit.figure` fails a cast member whose features fall under
  `FEATURE_MIN` against the skin. On a dark place, draw people with `rim='auto'`: where a head's outline would be
  lost in the background, a thin back light lights its edge. `-scenes.png` stands the whole cast in front of six
  scenes and fails a head whose outline reads under `RIM_MIN`. Never leave a person out, or lighten a skin, to
  make a scene work: light the person. **check**
- **Talking and singing use the visemes.** `figure.VISEMES` holds the nine mouth shapes of lip sync (rest, MBP, EE,
  EH, AA, OH, OO, FV, L); `speech.lipsync(words)` turns timed words (the film's `timing/`, any language with Latin
  letters; `lang='pt'` for Portuguese, where the lips stay open in "bom" and the u of "que" is silent) into shapes,
  and `figure.talk(expr, speech.mouth_at(track, t))` lays the mouth over any expression, so the eyes keep acting. M, B
  and P always close the lips; a pause hands the mouth back to the expression; nothing pops. `-mouths.png` shows every
  shape on several builds, expressions and head turns. With `by='sound'` (and `lang='en'` or `'pt'`) the shapes come
  from the word's real sounds (espeak-ng, through `motionkit.lips`) instead of its letters: pass it when espeak-ng is
  installed where the film renders. **The mouth goes a touch before the sound** (`speech.LEAD`, 45 ms: the lips are in
  place when the vowel is heard), a vowel too quick to open for opens less, and the lips of an M, B or P stay fully
  shut for a frame or more. `python -m motionkit.speech` checks it. **check**
- **A machine's face is a screen** (`robots.screen_face`): the same expression names as people's faces, drawn as lit
  shapes on a dark screen, so a cast of people and bots acts with one vocabulary. A screen never swaps in one frame:
  pass `expr_mix=robots.expr_at(plan, t)` (the old face shuts to a line, the new one opens, 0.3 s); switching off
  (`'offline'`) is eased the same way. Lit shapes are strokes at least a tenth of the screen's half-height wide, or
  they vanish at 60 px.
- **Robots come from the robot family** (`motionkit.robots.robot`), never drawn by hand in a film: one function, a
  `kind`, a pose NAME and an expression NAME, colours by brand name. An arm is always shoulder, elbow, wrist and claw
  from two angles (the joints cannot part), and a change of pose goes through `blend_pose` / `pose_at` (0.45 s).
- **A robot moves by the distance it has covered**: pass `dist=` (pixels) and the walkers step with planted feet, the
  rover's wheels turn by distance over radius, its tread lugs travel with the ground. A hovering bot drifts from side
  to side and leans; it never bobs up and down. `python -m motionkit.robots` fails if a planted foot slides more than
  0.5 px or a wheel's rim does not travel the distance. **check**
- **A family is told apart by silhouette, not by colour.** Every robot kind has its own head around the same screen
  (`head_style=`: box with ears, visor helmet, dome on a collar, hood with a brow; two kinds carry the screen on the
  body), and long arms hang close to the body (`hang` in `robots.KINDS`): arms held out at rest read as a scarecrow.
  A hand is stout (a palm and three short fingers, or two thick claws); thin splayed fingers read as a spider.
- **A walk seen from the front falls near one line.** Feet that step at standing width waddle; `robots.walk_to`
  narrows the track on the way (`track` in `robots.KINDS`, only as far as the legs reach) and opens it again on the
  last steps. A flying thing's ground shadow shrinks and pales with height (`robots.shadow_k`) but is never lost.
- **A tool belongs to the wrist, a prop to the tool.** A robot's welder, brush, screwdriver, tray or magnet is
  `robots.robot(tool={'r': name})`, never a shape drawn near the hand; what it carries or works on is drawn at the
  returned `tool_r` / `tool_l` point. A tray stays level whatever the arm does (**check**), a tool is drawn larger
  than the wrist or it is lost at film size, and a drone that lands uses `robots.dock_at` (never rises, shadow only
  grows: **check**).
- **A walk that starts or stops is planned step by step.** A stride that only fades in or out lets a planted foot
  slide. `robots.walk_to()` puts every foot down once, from an opening step to a closing step taken standing, and
  `robot(steps=)` draws it; the sheet command stops when a planted foot moves, both feet are in the air, or a leg is
  stretched past its length. **check**
- **What hangs follows late.** A load under a drone or a hook is drawn with `robots.sling()` at the angle from
  `robots.swing_at()`: it lags a start, swings on past a stop and settles, worked out from time alone so every
  frame gives the same answer. Never rigid under its carrier, never a sine on a loop. **check**
- **A front view hides the knee.** A two-part leg seen from the front bends towards the viewer: the knee sits on the
  line from hip to foot. Solving it sideways gives bow legs or crossed legs (both happened on the first sheet).
  While walking the hips close up under the body and the knees bend the way it goes.
  Robots too: a walker robot's knee seen from the front or from behind sits on the line from hip to foot and never
  changes sides mid-stride (`robots` check knees). **check**
- **What a machine carries is drawn where its gripper is**, not where it was told to go: `robots.arm` returns the grip
  point (it stops short of a target out of reach) and the prop hangs there (`hold=`). An arm keeps its elbow on one
  side for a whole move (`elbow=`); switching sides between two frames is a jump. **check** (parts keep their length,
  the gripper is on every reachable target)
- **Seen from behind, the work is in front of the robot**: an arm at work (reach, grip, aim, held, hold, both) and what
  it holds go behind the body; a thing held in both hands (`hold2`) turns all the way round (box side and back, tablet
  edge, broom in front); a thing in a posed hand that points away is as short as its forearm, never swung upright
  (`robots` checks behind, held). **check**
- **A crowd of bots has no twins**: `robots.swarm` gives every bot its own seed and clock and steps kind, colour,
  expression and pose by different amounts, so no two neighbours look or blink alike. **check**
- **A broken, charging or sleeping robot is a state, eased in** (`robots.robot(state=, state_k=)`): the head goes
  askew, the screen changes through its own shut-and-open, sparks and smoke swell and fade (0.45 s a spark), a
  glitch is a twitch of half a second, never a one-frame jump. A hovering bot that rests lands first, and its arms
  rest out to the sides: hanging arms went through the floor on the first sheet. **check** (the twitch per frame)
- **A screen stays dark and its lights stay bright in every look.** In a look whose ink is light (chalk, blueprint)
  a screen filled with `'ink'` turns pale and the face is lost; `robots.screen_face` then takes the darkest of ink
  and background, and lifts the LED colour until it contrasts 3:1. Feet, tracks and bases drawn near the ink get the
  trim colour instead when the ink would vanish into the background. Check a new character on a dark look and on a
  light-ink look (`-looks.png`), not only on the two example brands.
- **A robot turns with `turn=`** (0 front, 0.5 three-quarter, 1 side, towards `facing`), eased over 0.3 s or more,
  never by swapping two drawings. What sits on the front (screen, panel) slides to the leading side and narrows;
  the far arm, ear or pod is drawn behind the body, the near one over it, placed behind the screen so the face is
  never covered (on the first sheet the ear sat under the screen). A walk across the frame reads best at `turn=1`.
  **check** (a turn to the left mirrors a turn to the right; no jump along the turn)
- **A robot that talks follows the words**, like a person: `talk=robots.talk_level(speech.lipsync(words), t)` on its
  face, or on the `'speak'` screen (voice bars). The mouth is shut before, between and after the words. **check**
- **A claw reaches what it works**: the button, the knob, the thing handed over is a point, and the arm is solved to
  it (`robots.robot(reach={'r': (x, y)}, reach_k=)`), on top of any pose and eased in; never a pose that happens to
  end near the thing. Two robots that hand something over reach the same point, and the thing is drawn there.
  A target further than the arm is long is not reached (the arm stretches towards it): move the robot. **check**
- **What rides on a belt moves with the belt**: `robots.conveyor(dist=)` moves its lugs and turns its rollers by the
  same `dist` a film adds to the x of the things on it. One number drives both, so nothing slips. **check**
- **A robot switches on and off in steps**: `robots.robot(..., **robots.boot_at(t, t0))` (dark screen, loading, the
  face; the slumped body straightens) and `shutdown_at`. Never cut from an off robot to an on one inside a shot.
- **A robot that goes round a corner goes by `robots.route()`**: never move x and y along a path by hand (the feet
  slide and the view snaps). Corners are rounded and taken slower, and it stops with a settle. **check**
- **A thing held in both hands goes by `robots.hold2()`**: the hands cup a box or a tablet at its lower corners with
  the fingers over its front, and a broom crosses the body; never two `reach=` points and a box drawn between them
  (the elbows splay and the box hides the hands). A robot hands a thing over with its elbow down (`elbow='down'`);
  `'out'` is for reaching up or across. **check**
- **A robot walking away is seen from behind** (`turn` 1 to 2, which `route()` gives by default), and on a floor in
  perspective it shrinks with distance (`route(..., horizon=y)`): never scale a walker by hand along a path. A head
  shake must move the face: a turn of -0.45 to +0.45 moves the screen at least 0.1 of its width (`check_shake`).
  **check**
- **A robot moves like a machine**: `robots.servo_at()` and `robots.gesture()` (quick, a hair past, a dead stop, a held
  beat). Use `organic=True` only for a robot meant to feel soft. A robot dance is `robots.groove(t, beat, count)` with
  its `loop=` passed on, so the loop's first frame equals its last and the hits land on the beat. **check**
- **An android points with `aim=` and holds with `held=`** (`robots.holding(name)` for a tool); a prop is drawn from
  the `grip_` anchor, never at a guessed hand point. Elbows bend at most 150 degrees and, seen from the side, only
  forwards. A person's hand meets a robot's thing through `robots.person_reach()` (`handover`, `high_five`), never by
  a guessed reach. **check**
- **Every robot kind reads as a black silhouette**: a new kind gets its own head style (`check_silhouettes`). A robot
  seen at three-quarters shows the side of its box-like parts; ease every turn over at least 0.3 s. **check**
- **A held thing is drawn under the claws that hold it** and the claws end on its sides: `robot(hold=)` draws the prop
  first, then the arms. Drawn on top, the box hid both hands and looked glued to the chest (first pose sheet).
- **A character that faces left is the mirror image, drawn with a real mirror** (`ctx.scale(-u, u)`), not with
  `core.at(sx=-u)`: `at` keeps a scale above zero, so the mirrored pet was drawn as a hairline and the sheet showed
  empty places. Every side-view character gets a left-facing row on its sheet.
- **Original designs only.** Nothing that looks like someone else's mascot or logo.
- **A run is a walk's rules at a longer step, never a bounce.** `figure.run(style, dist)` is driven by the distance
  covered like `walk`: the foot on the ground stays where it landed, both feet are in the air between steps, and
  the hip height is constant, so the flight shows in the legs (the heel kicks up behind, the knee drives forward)
  and never as a bob of the head. The foot comes down already moving back at the ground's speed, so it lands
  without a skid; the trunk leans in and the bent arms pump opposite the legs, the hands below the chin so a front
  view keeps the face clear. Move the person by the same `dist` (px = dist x height / `height_of(build)`), or the
  feet slide. `gait_report(run)` and `gait_report(walk)` fail a foot on the ground that moves more than a quarter
  pixel, a foot under the ground, a joint past its limit, a hip that changes height and a cycle that does not
  close; `-run.png` shows twelve phases from three angles on three builds.
- **Animals are drawn by the animal rig** (`motionkit.animals.animal`), never by hand: one quadruped skeleton, each
  animal a parameter set in `KINDS`, sized by its height at the withers (`SCALE` for a cast to scale). The hind leg
  bends backward (the hock), the foreleg forward; a standing leg is straight. A leg starts inside the body and the
  body is drawn over it, so no pose opens a gap; the far legs are darker. A walking animal gets `dist=` (the px it
  has covered) and its feet stay planted; it idles by breathing (the chest widens), ears and tail, never by bobbing.
  A change of pose goes through `animals.blend`. `python -m motionkit.animals out/animals.png` fails on a sliding
  foot, a cycle that does not loop, a foot off the ground or a joint under it. **check**
- **Measure a standing leg from where it really starts.** A leg bone length taken from another height than the
  joint it hangs from stood every animal on bent zig-zag legs; the rest length is the standing distance from joint
  to ankle, and reach for a stride comes from a few percent of stretch, not from slack.
- **An ear never covers the eye, and face marks flip colour on a dark face.** A wide hanging ear set near the eye hid
  every expression; a dark-faced sheep lost its ink eye (the marks are drawn in the paper colour there).
- **A bird walks or flies, it does not hop.** Hops read as the bouncing the owner turned down: a bird on the ground
  walks with planted feet and thrusts its head forward (`animals.bird(mode='walk', dist=)`), and a bird in the air
  beats its wings while its body follows one eased arc (`animals.glide`), never a sine bob. A stride longer than
  the leg can reach fails the check (it did for the first crow) instead of lifting the foot off the ground. **check**
- **A limb is one outline, not discs and strips.** A body built from overlapping circles looks whole in a flat or
  sticker brand, and shows every construction circle in a manner that draws each outline (hatch, chalk, marker).
  Rump, back, neck, throat, chest and belly are one path (`animals._chain`), and so is a leg with its paw and a
  tail; test a new character on a hand-drawn style from `styles/` as well as on the flat and the sticker brand.
- **A prop is placed from the body that holds it, never the body from a guess.** A seat's top comes from
  `figure.seat_y(build, y, height)` so the hips rest ON it; a thing in a hand is drawn at `figure.grip(rig, 'R')`
  (the palm's middle and the direction of a bar held across it) and `figure.hand_over(ctx, rig, 'R')` then closes
  the fingers over it, the thumb staying behind (a wheel's rim, a mug's handle, a phone); a box carried in both
  hands is centred on `figure.held_between(rig)`; a desk or a counter's top sits under the wrists of `'sit-type'`
  and `'lean'`. A seated person uses `'sit-chair'` or `'sit-type'`: both feet are solved flat onto the floor on
  every build (the older `'sit'` keeps fixed angles, which leave the soles about 0.03 heads off the floor).
- **A foot that pushes a pedal and the pedal are one curve.** `figure.pedal_foot(style, press)` turns the foot
  about its heel, which stays on its spot on the floor, for press 0 to 1; the pedal is drawn at
  `figure.sole(rig, 'R')` (the ball of the foot and the sole's angle), so the two cannot come apart.
  `pedal_report` fails a heel that moves, a toe that rises while the pedal goes down and an ankle past its limit
  (a short-legged build releases less far instead of breaking its ankle).
- **Hands have a shape only where the shape says something.** The default hand is the mitten. A pose names a shape
  per hand (`handR='point'`: `open`, `fist`, `point`, `thumb`, `grip`, `flat`), drawn in one colour as a palm, four
  fingers side by side and a thumb, chunky enough for phone size; `blend()` (or `('open', 'fist', u)`) closes a
  hand over time, never in one frame. The thumb's side comes from the arm, not from the facing: forward on a
  hanging arm, on top of a level forearm, toward the back on a raised arm, turned by the arm's `pron` (90 = palm
  down, for typing or a counter), and the left hand mirrors the right; a hand seen edge-on narrows instead of
  flipping. `hand_report` checks the sides; `-hands.png` shows every shape at four arm angles from four views.
- **A named pose that puts a hand at the head says so.** `'phone-ear'` and `'point-up'` are in `HANDS_UP`; every
  other pose must keep both hands off the face from yaw 0 to 180 (`pose_report`), which is why the thumbs-up sits
  at chest height. `-poses.png` fails a pose that asks a joint past its limit or leaves a foot off the ground.
- **A herd is never one animal copied.** `animals.herd` gives uneven gaps, sizes, tints, poses and idle timing, turns
  a few round and draws the far ones first, higher and smaller. An animal changes expression through
  `animals.acting` (ears, tail and mouth ease; the eye changes behind a blink), and carries things at
  `animals.anchor(rig, 'mouth' | 'back' | 'collar')` so they move with the body part that holds them.
- **A pet that looks at the camera is `animals.front`**, not the side view turned: it sits facing us with two eyes from
  the `faces` menu, a head tilt and ears that hang beside the face (ears hung from the top of the head covered both
  eyes on the first sheet).
- **To sit, an animal keeps its hind feet where they are.** The hips come down over the hind feet, the shoulders
  come back and the forefeet STEP back under them (lift, go, land, the near one first: `animals.blend` does it);
  the first sit slid all four feet forward along the ground. The hind leg changes its fold early, while it is
  still straight, and the check fails a joint that jumps in one frame of a one-second sit. **check**
- **A walk ends in a halt, not in a cut to the stand.** When an animal stops, keep passing its last `dist` and run
  `settle=` from 0 to 1 over about half a second: every foot steps to where it stands. Switching from the walk
  to the standing pose in one frame moved all four feet at once (seen on a test strip, 11 Dec). **check**
- **Parts of one shape are wound the same way.** A leg traced one way round and its hoof the other punched a white
  band where they overlapped (cairo's winding fill); every path helper of a character goes the way `ctx.arc` goes.
- **A collar, a lead and a thing in the mouth come from the rig.** `collar=` sits on the neck at every pose,
  `animals.leash(ctx, hand, animals.anchor(rig, 'collar'))` hangs between two moving ends, and two animals of a kind
  in one shot get different `markings=` or `tint=`. A gallop keeps the back level: speed shows in the legs and the
  ground covered, not in a bounce.
- **A jump is one arc with a cause and a consequence, and it leaves the ground at the arc's own speed.**
  `figure.jump(style, u)` is a pose for u = 0..1 over about 1.1 s, never looped: the crouch gathers (arms back),
  the legs push through the toes, the body flies one parabola with the knees a little tucked, lands on the toes and
  the knees absorb it. The push speeds up into the take-off and the landing slows out of it (eased to a stop at
  both ends, the body halted on its toes before it flew); the arms swing on one slower curve across the phases
  (inside the push alone they moved faster than an arm can) and clear of the trunk. The body's height is the pose's
  `'_lift'`, which `person()` applies itself: keep drawing the person on the same ground point and shrink the
  contact shadow there by `rig.lift`. `jump_report` fails a foot off the ground before take-off or after landing,
  a joint past its limit and any joint whose speed jumps from one step to the next.
- **On stairs the feet land on the steps and the path goes up before it goes forward.** `figure.stairs(style, dist)`
  is driven by the distance along the floor: each foot lands flat in the middle of a step, two steps above where
  it left, and stays until it pushes off its toe; in the air the foot rises first and only then moves on (the toe
  leaves right under the next step's edge), on a path laid in the world, not relative to the moving body. The body
  rides the slope steadily (`'_lift'` again), which is travel, not a bounce. Draw the steps with the pose's own
  `'_stairs'` (tread, rise). `stairs_report` fails a planted foot that moves or is off its step, a foot through a
  step, a joint past its limit. Only the climb is built: the first step from the floor, the last onto the
  landing and the way down are not.
- **A mood changes the walk by one number, and stays inside the joints.** `walk(..., energy=)`: -1 shortens the
  step, barely lifts the feet, hangs the trunk and head and stills the arms; +1 lengthens the step, leans in, bends
  and pumps the elbows and pushes off sooner (a longer step with the old timing asked the ankle for more than 40
  degrees). 0 is the walk as it was, to the pixel. Move the person by the same `dist`; the stride is the pose's
  `'_stride'`.
- **An animal is not a box on sticks.** A trunk that is a rounded bar and legs that are even strips read as a table,
  whatever the head says. The trunk and the neck are one smooth ring through withers, back, croup, buttock, flank,
  belly, brisket, breast, throat and crest (`animals.body_outline`, per-kind numbers in `prof=`: `dip`, `wither`,
  `croup`, `tuck`, `sag`, `breast`), so the neck flows out of the shoulders and the belly rises to the flank; a leg
  has a width at every joint (thigh or shoulder, the muscle under it, hock or knee, thin cannon, fetlock, hoof or paw)
  and the hind leg stands bent at the hock. The check fails when that ring crosses itself or goes under the ground in
  any pose. A fleece is one scalloped ring too, and dark legs are stockings from the hock down, not trousers.
- **A small animal is shown at the size a film uses it.** On a to-scale line-up a cat is 25 px and has no face:
  the family sheet shows the small kinds again closer, and at 60 px.
- **An animal's secondary motion lives in the spine, the head, the tail and the ears, never in a bob of the body.**
  In a gallop the back arches as the hind feet come under and stretches as the forefeet reach (the hips slide, the
  outline changes; the shoulders keep their height: the check fails on `the shoulders bob`). In a walk the head
  nods twice a cycle and turns against the neck so the face stays level. On a halt (`settle=`) the head goes on a
  little, and the tail and ears swing on link after link and die out; each of these is zero at `settle=0` and at
  `settle=1`, so nothing pops when the halt starts or when the film goes back to the stand. Breathing moves the
  belly line, not the back.
- **A sitting or lying animal shows its haunch and hind paw.** With the hind leg only folded away behind the body, a
  sit read as a plank leaning on two legs; the haunch (a round thigh over the hip) and the paw in front of it grow
  in with the pose (`h_fold`), inside the body's outline.
- **A rider sits on the animal's back, from the rig.** `animals.ride(ctx, rig, height)` seats a person of the figure
  rig on `anchor(rig, 'back')`, facing the way the animal faces, with reins from the hand to the mouth; the person
  and the animal keep their real sizes (a horse of 1.55 m at the withers, a person of 1.7 m).
- **An animal seen from another angle is the same rig turned** (`yaw=`, `pitch=` on `animals.animal`), never a second
  drawing: it walks toward or away from the camera moved by `animals.travel(dist, yaw, pitch)` so its feet stay
  planted, the far legs are drawn behind the near ones at every yaw (`animals.leg_order`), and a turn-around passes
  through every angle in between without a pop. `view_report`, `order_report` and `turn_report` check it. **check**
- **A hand that touches an animal comes from `animals.pet` or `animals.feed`**, and a game of fetch from
  `animals.fetch`: the person is posed so the middle of the palm lies ON the point (the crown, the nose, the back,
  the lips), the animal leans or stretches to meet it, and the ball goes from the hand to the mouth and back without
  a jump. Two animals greet with `animals.sniff`, follow one another with `animals.in_file`, and a bird lands on a
  back with `animals.land_on`. `contact_report` fails a contact that does not meet. **check**
- **A tail, ears and a mane follow late.** In every gait the end of the tail swings later than its root and at least
  as wide (`follow_report`); a head that looks at a point (`look_to=`) turns with the neck doing its part, inside
  what the neck can do (`look_report`). **check**
- **Two people who touch come from `motionkit.together`**, not from two `figure.person` calls posed by eye: the
  contact is planned in one world and each arm solved to it, so the hands meet at every build and view. Put the
  spark or the sound at the returned `contact` and `hits`, never at a guessed point.
- **Check `planned` before you use a pair.** A move returns `planned: False` when this pair of builds cannot do it (a
  child's high five with a tall adult, a short arm round a big belly to the shoulder). Pick another move, swap a and
  b, or another pair; never scale or stretch an arm. In a side-on hug the taller one's arm crosses the shorter
  one's face: frame it from the three-quarter view, or let the shot be about the hug and not the face.
- **`python -m motionkit.together out/together/together.png` must end with `0 failures`** after any change to the
  figure rig, the hands or the cast's builds: touching parts within 4 px and in depth, no hand in the other's torso
  or head, no sliding foot, no limb that changes length, no joint past its limit, no pop, no ring in the paint
  order. **check**
- **The order of two people's parts comes from depth** (`together.paint`), never from drawing one person and then
  the other. A touching hand is a traced 3D hand and costs about half a second a frame: review a touch on a strip
  of frames, not on a full preview. A pair's plan is worked out once in each process: a dance turn takes 4 to 30 s
  before its first frame, so do not read a wait there as a hang.
- **A face the lens sees stays readable.** A forearm, a hand or a held thing covers at most a quarter of a face,
  except for a sweep of 3 frames or less, and while a face is turned to the lens the better seen of the two shows at
  least 40% (`together.face_facts`, checked at views 0 and ±35). A hug through a camera move that crosses view 12
  passes `heads=` so the heads do not switch sides. **check**
- **Hands that meet, meet**: on every frame of the contact, palm to palm, fist to fist or rim to rim, at most 3 px of
  air and at most .05 overlap, and a 3D hand stays on its wrist. A hand reaching for a contact travels on an arc (a bow
  of at least 5% of the way) and starts slowly (at most 45% of its top speed at first). A head meant to be on a thing
  points within 10 degrees of it (`together.gaze`). **check**
- **Chain moves with `together.walk_up(then=...)`**, not by cutting between two moves that place the pair differently.
- **A move that ends in a walk turns by stepping**: `together.walk_off(first=...)`, never a yaw under planted feet and
  never a cut. Each person pivots on the ball of the inside foot while the other foot steps round, then on the landed
  foot; the ball does not move while it carries the turn. **check**
- **Both sides of a seam agree.** Where one part of a move hands over to the next, every joint is in the same place
  (within .004) and moving at the same speed (within .9 a second) a hair either side of it; a seam that pops or lurches
  fails `python -m motionkit.together`. **check**
- **A running tally gets a payoff**: the things it counted come back together at the end (the together reel's photos
  land as the album) under a title that holds 1.5 s or more, and the film ends on it.
- **A thing carried into a move is in hand all the way**, and that arm stays still. Someone who pulls another up
  leans back with the weight behind straight arms (`pull`); a thing two people carry stays level (`level`); arms at a
  table are planned clear of its top. A turn spins on a planted ball: the ball does not move, every other foot lifts
  to move, and the hands held over the head stay together on every frame. A move planned for a film's camera is
  checked from that camera too (`views=`). **check**
- **A person who turns on the spot steps round, one foot at a time.** A yaw that changes under two planted feet
  slides both feet sideways (the body spins like a sign). `figure.turn_step(style, u, a, b)` pivots on one planted
  foot while the other lifts and comes round, then on that one; draw it with `yaw=p['_yaw']` and `person()` moves
  the body by the pose's `'_shift'` so the pivot foot stays exactly where it is. Give it 0.6 s or more.
  `turnstep_report` fails a pivot foot that moves on the screen. (`turn_yaw` alone is for a head-and-body turn of a
  person cut off above the feet, or one who is walking.)
- **Sitting down, the feet stay where the person stood and the hips go back to the seat.** A blend from standing to
  a seated pose slides the feet forward under a body that sinks on the spot. `figure.sit_down(style, u)` keeps
  both feet on their spots: the trunk leans forward, the hips travel back and down, the trunk comes up; standing
  up is `1 - u`. `person()` moves the body back by the pose's `'_fwd'`, so the film keeps the standing ground point
  and puts the seat at `seat_x(build, x, height, yaw)`, `seat_y(build, y, height)`. `sit_report` fails a foot that
  moves and an end that is not `'sit-chair'`. (Neither `blend` nor `act_at` knows the seat: they are for standing poses
  and for arms.)
- **A person who walks while holding something is a gait plus a pose's arms.** `figure.with_arms(p, name, style)`
  puts the arms and hands of a named pose (`'carry'`, `'phone-ear'`, `'phone-look'`, `'point-at'`) on a walk, a run,
  the stairs or a turn; `sides='R'` leaves the other arm swinging. The prop is still drawn from the hands
  (`held_between`, `grip`, then `hand_over`), so it travels with the body and never floats beside it.
- **A driver is posed by the numbers that drive the car.** `figure.drive(style, press, steer)` seats the person,
  puts the right foot on the pedal by `press` and both hands on the rim at ten and two, turning WITH the wheel by
  `steer` (the palm is aimed at the rim, not the wrist); the wheel is drawn from `figure.wheel_of(rig)`, which places
  it on the line through the two palms (a broad build's arms
  stand off the trunk and reach a little short of an aimed point, so the wheel follows the hands). The film uses
  the same `press` and `steer` for the car's speed and its turn. `drive_report` fails a hand off the rim, an arm or
  a leg past its reach and a joint past its limit over every press and steer on every build.
- **A move starts and ends on the pose it joins, and what it touches is placed from its own numbers.** A move from
  standing starts at `'stand'`, a kneel ends at `'kneel'`, sitting starts as `sit_down` starts
  (`figure.action_report(start=, end=)`). Planted feet are listed in `'_planted'` and must not slide; held things are
  in `'_touch'` and must be within `TOUCH_TOL`. A prop is drawn from `'_obj'`, `'_box'`, `arm_rests`, `wall_at` and
  `rail_h`, never placed by eye. **check**
- **Weight shows in the body.** A heavier push leans in more and a heavier pull sits back more; a heavier box leans
  the body further back at the end of the lift; a load in one hand bends the trunk the other way, more for more, and
  does not bob (`weight_report`). A lift from the floor keeps the hips above the knees, the chest over the box and the
  arms straight down to it (at a 46 degree trunk the hips sank below the knees: a squat, not a lift). Hands pushing on
  arm rests keep the back upright and the elbows back (leaning forward raised them like wings, 74 degrees; the check
  fails over 55). Effort faces (`'strain'`, `'yawn'`) are mixed in with `figure.face_mix` and stay out of `EXPR`.
  **check**
- **An arm solved every frame keeps one elbow direction for the whole move**: choose the pole once per build and solve
  with `figure.arm_to(..., fallback=False)`; a pole that only nearly reached flipped to another elbow frame by frame.
- **Stairs: one tread a step.** A foot lands on the middle of a tread (flat going up, toe first going down) and stays
  until it pushes off; the swing foot clears every edge; going down, the weight drops onto each step
  (`figure.flight`, `flight_report`). **check**
- **A person looks at something with the head first and the eyes for the rest**: `person(..., look_at=(x, y))`
  instead of setting `turn`, `nod`, `lookX` by eye; the head turns up to 65 degrees and nods from 30 up to 35 down,
  the eyes take what is left. A nod and a shake turn the whole head (`rotate=True`) and a shrug lifts the shoulders
  (`figure.shrug`). **check** (`gaze_report`, `head_report`)
- **A person on the floor rests on it by the numbers.** Sitting cross-legged (`'sit-cross'`) puts the seat and both
  soles on the floor; lying down is `figure.lie()`, never a standing figure rotated by hand: the seat, back and heels
  (on the back), or the shoulder, hip, lower knee and forearm (on the side) rest on the surface, the head on it, a
  pillow or a sofa's arm. Get there with `sit_floor`, `lie_back`, `get_up` and `kneel_down(short=True)`. **check**
  (`floor_report`)
- **Animals meet people on their anchors**: an animal that jumps onto something lands on that thing's own anchor
  (`animals.lap_of(person)`, a sofa's seats) forefeet first through `animals.leap`; a cat at a person's legs passes
  in front of one shin and behind the other (`animals.rub`); a dog on a lead keeps the lead's length
  (`animals.walk_dog`). An animal drawn through `look.character` keeps a pupil and a glint in each eye. **check**
- **A character is drawn by the same hand as the room.** In a film whose brand has a manner (or a finish that redraws
  the frame), people take it by themselves: `figure.person`, `figure.lie`, `workdesk.draw` and every `together` move
  (from 60 px tall up; `manner=False` keeps one flat). An animal, a mascot, a robot or a prop, or a person with things
  drawn on them, goes through `look.character(ctx, draw, at=(x, y))`, `at` being the point it stands on; a person inside
  it is never styled twice. A person painted in parts with things between them (a desk over the lap, another's arm) is
  one drawing shown part by part (`figure.InManner`), and a hand drawn apart takes the skin and the line of that
  drawing. `python -m motionkit.figure out/figures.png drawing` draws people in seven looks (`-looks.png`) and fails one
  who is missing or stayed flat (people on the floor used to vanish in every styled film). A
  colour keeps one ink in every frame (an ink is chosen from the colour, never from what touches a part in one frame);
  a face keeps its eyes readable in every brand's inks (`FEATURE_MIN`) and is only ever given a skin ink; a garment
  never prints in an ink that reads as skin when another is nearly as near, and two parts in one ink that touch keep a
  thin seam of the page between them. `python -m motionkit.styled` checks every built style. **check**
- **A vivid garment never prints in an ink that reads as skin** (`styled` number `bare`, floor 0.05), and only a face
  is drawn as skin: a face is found by its features (eyes or a mouth inside a skin-coloured part), so a brown shoe,
  brown trousers or the back of a head keep a garment's ink. A dark part that must lift off a dark page keeps its
  hue first (navy goes blue-grey, never olive). **check**
- **Dark hair keeps its value class in every look**: a part in a dark hair colour keeps a dark ink on a dark page and
  is parted from the page by a light rim or the manner's line; black hair never prints grey (`styled` check hair).
  **check**
- **One thing, one ink, from every side**: the hair on the head and the lengths behind the neck, a pair of shoes, two
  legs of trousers. Their shades are tones of one colour, never matched to an ink each (21 Dec: an auburn head had a red
  cap over brown lengths in a woodcut, and turned brown again in profile). **check** (`tests/test_styled.py`)
- **Two people styled with `look.character` are drawn one per pass**: in one pass the second person's skin is painted
  grey. A together move in a styled film draws each person in its own pass (`examples/day-reel/cast.py` `pair()`). A
  drawing that cuts with a cairo operator (`figure.lie`, anything with DEST_OUT) vanishes inside the trace: draw it on
  a pixel layer of its own first (`layer()` there).
- **A grid floor is laid only on its key colour** (`fx.grid_floor`): keep the brand's `floor` at least 0.03 away from
  `bg`, `night` and `screen`, so people, props and screens hide it. A docs picture is at most 1920 px wide and about
  500 KB (the scenes overview, one cell per scene and dial, is the one larger file).

## Physical sense (owner, 11 Dec: "we need to check semantics and physical sense")

- **Check earcups against ears through a turn.** Use the ear centres from `figure.draw_head` at both
  ends and midway through the turn. For a 3D head, use `figure.head_view` and the projected head centre.
  For a flat head, rotate its centre about the neck once. Join both arms of the band at the crown.
  Hide the far cup behind the head as it turns. Watch for a sliver across the cheek or a gap over the hair.
- **Check both ends of a handle.** The hand solver gives you the grip. Fit the two roots of the loop
  to the visible side wall below the rim, allowing for taper. Paint the fingers behind the loop, the
  ceramic over the roots and the thumb over the grip. Compare the lift, the held pose and the next cut.
- **One size table for the cast** (owner, 21 Dec: "the moment the human is lying on the ground, he's tiny compared to
  the agent size"). A film with more than one character writes down once how tall each stands against a person, and every
  shot takes its sizes from that table through one function (`small(who, dev_height, near)`), lying, sitting and in
  close-ups too. A mascot beside a person is clearly smaller than the person (0.35 to 0.45 of the height) unless the
  story says otherwise.
- **A hand on a soft thing comes with its forearm** (same review, a pillow held to the ears: the hands "are floating in
  the top of the pillow instead of being connected to his arms"). `figure.hand_over(..., None)` draws the hand alone: it
  is for a thing smaller than the hand. When the thing also covers the wrist, `figure.arms_over(ctx, draw, rig)` comes
  first, then `hand_over` for the fingers.
- **What comes out of a box comes from inside it** (same review: "it's shown in front of the box when it should come
  from inside the box"): the far wall, then the thing, then the box's front; it starts below the rim and rises.
- **A liquid lies on the floor**, drawn before everything that stands there: a puddle runs under the boxes beside it and
  never crosses their fronts (same review).
- **A creature plays an instrument with the body it has** (same review: a bug hitting a drum "with his hands ... it's a
  little bit weird"). No hands: it jumps on the skin, and every landing is a beat, the skin gives and springs back.
- **Leave open space under a parasol.** Match the ribs to the pole’s material and color. Join them to the pole
  and panel seams. Keep the background visible between them and the ribs behind the person during a reveal.
- **Every film passes `python -m motionkit.sense` before its first preview** and after every change to a shot: the
  kit's staging checks pass, and `sense.md` answers, from full-size crops, for every shot: who uses what (they face
  it and reach it), what every thing stands on, what every hand holds (fingers from outside the outline), layer
  order, one camera and true sizes, and the cause of every move. **check**
- **A person at a desk, a computer, a laptop, a phone or a mug is drawn with `motionkit.workdesk`**: the props are
  placed around the seated body in its own frame and drawn with the person's camera (yaw and pitch), sizes come from
  the body part that uses them (`BY_HAND`, `REAL_CM`), the layer order comes from the geometry. Never a flat prop
  set beside a person by pixel numbers (the desk film's seven rounds: docs/postmortems/2026-12-11-desk-monitor-grip.md).
  `python -m motionkit.workdesk --check` runs every build x view x device x grip, on every core. **check**
- **Nobody stands behind a desk to work at it.** Found on the kit's own reels (21 Dec): the late-night desk's developer
  stood there, arms through the desk top, legs showing under the closed front. `DESK.typist(ctx, t, dial, build)` of
  `scenes/late-night-desk` seats them with both hands on the keys and lays the arms over the desk top; a closed front
  reaches the floor and hides whoever is behind it. **check** (`tests/test_scenes.py`)
- **A face or a pose in a film eases too**: `expr=figure.expr_at([(0, 'neutral'), (0.55, 'deadpan')], dial)` and
  `pose=figure.act_at(build, [(0, 'stand'), (2.0, 'shrug')], lt)`, never `'a' if t > 2 else 'b'`, which swaps it in one
  frame. The clock can be the scene's dial. **check** (`tests/test_scenes.py`, on every example film)
- **A screen faces the eyes of the one who uses it.** No single camera sees a face and a screen that face each other
  square on: show the face in a three-quarter view and the screen over the shoulder, or use the `face-and-screen`
  view, where the screen is turned at most `CHEAT_MAX` (35 degrees) off the eye line, the most a person still reads
  it at. **check**
- **Held things go through `workdesk.hold`**: placed from the palm, sized by the hand, fingers following the thing's
  surface so they come round its edge from outside and end on it; seen from behind the body, the thing is drawn before
  the person (`held_behind`). **check** (`grip_problems`, `--grips` sheet)
- **A held thing sits on the inside of the hand** (owner, 11 Dec: "It is holding the mug outwards and not inwards"):
  the palm faces the body's midline and a little forward, the thing lies between the palm and the midline, the
  fingers come round its far side and the thumb stays on the near side. `grip_problems` fails a thing on the outside
  of the hand, and `--check` proves the check catches one. **check**
- **The chair is ordered against the body part it can hide** (owner, 11 Dec: "I can see the feet of the character
  behind the chair. Double check every angle."): its base against the feet, its back against the hips, every depth
  measured level at the floor, never at a height the camera's pitch can push forward or back. `check` fails a part
  that is nearer than the body but drawn under it, or behind it but drawn over it, in every build, view and device,
  and `--check` proves it catches seat sides drawn under the feet. **check**
- **One 3D model decides what covers what** (owner, 11 Dec: "Over the shoulder still has the foot in front of the
  chair"; "the chair back cuts through his back"; "the elbow is in front of the torso"): every piece of a desk shot
  has volumes in the person's frame (`motionkit/occlude.py`), and a piece is drawn after whatever it hides along the
  camera's line, never by hand-made rules per view. A pair that hides each other is cut in two (the torso at the desk
  top's height). `check` fails an order the model contradicts, a mutual pair left uncut, and any body part passing
  through furniture; `--check` proves it catches seat sides drawn under the feet. **check**
- **A chair is one object** (owner, 11 Dec: "The chair back connector to the chair seat is not horizontally centered,
  and it is passing the limits of the seat"): the backrest's post rises from a bar under the seat, centred on it, and
  the backrest stands behind the body's drawn rear, never through it. The seat's top hides nothing; its sides hide
  what hangs behind them. **check**
- **The desk holds what stands on it** (owner, 11 Dec: "the monitor stand is trespassing the limits of the table"):
  the desk grows to hold the monitor's foot with a margin, and its near edge stays clear of the belly. `check` fails a
  stand foot or a laptop past the desk top's edge; `--check` proves it. **check**
- **A laptop has a real laptop's proportions** (owner, 11 Dec: "This laptop is too short ... The proportions of a
  laptop are wrong"): base about 32 x 22 cm (16:10 screen), lid as tall as the base is deep, open about 105 degrees,
  never much wider than the shoulders (a wide or round build turns its forearms in instead). **check**
- **Typing arms hang at the side** (owner, 11 Dec: "In this angle ... the entire arm is in front of the torso"): the
  elbow under the shoulder and beside the body, the forearm forward to the keys. `check` fails an upper arm more than
  30 degrees forward or inside the shoulder line. **check**
- **Fingers bend toward what they hold, never backward** (owner, 11 Dec: "The fingers are bending outwards. That's not
  humanly possible."): every finger joint bends toward the palm and inside its range, and no part of the hand goes
  into the thing it holds. `hands.problems` fails a finger bent backward or through the thing, and `--check` proves
  both. **check**
- **A phone's screen faces the eyes that read it** (owner, 11 Dec: "the phone should probably be before the hand
  because how the user is going to see the screen"): when the lens sees the screen it is drawn over the palm with the
  fingertips on its border; when it sees the back, the hand lies over it. `grip_problems` fails a screen turned more
  than `CHEAT_MAX` from the eyes; `--check` proves it. **check**
- **The legs are two pieces against a chair** (owner, 11 Dec: "Her butt and leg are still in the wrong order. I can
  see them in front of the chair seat"): the whole legs go under the seat, which hides the shins hanging behind its
  front, then the thighs are drawn again over the seat they lie on (`figure.draw(only={1.05})`). The seat runs from
  under the backrest to a hand short of the knees. **check**
- **A far elbow never shows through the torso** (owner, 11 Dec: "her elbow is still appearing on top of the torso on
  the side view"): any pair of torso and arm that hide each other cuts the torso at the desk top's height, along the
  body axis the camera sees longer. **check**
- **From behind, hanging hair covers the back of the head** (owner, 11 Dec: "her head is appearing below the hair ...
  She looks like a little bald"): once the face has turned away, long hair, a bob, locs or a ponytail is drawn
  again over the head from the crown down. `--check` fails skin or the skull's cap showing there. **check**
- **While the face shows, hanging hair lies behind both shoulders** (owner, 11 Dec: "her hair that is behind
  everything, still appearing on top of the short sleeve of her shirt"): long hair is its own layer, under the
  torso and both upper arms and sleeves, in every view where the face is seen (`figure.draw` and `workdesk`).
  `--check` fails hair drawn over a sleeve and proves it. **check**
- **A desk is one box** (owner, 11 Dec: "the vertical poles of the table ... should be behind the tabletop, not in
  front of it ... The geometry of the table is wrong as well"): four legs, one under each corner just inside the
  top's edge, a modesty panel between the far two, nearly flush with their outer faces, so no leg stands out in
  front of it; the legs and the panel are always drawn before the top. `check` fails a leg over the top, a leg away
  from its corner and a panel set back; `--check` proves all three. **check**
- **A mug held by its handle: fingers through the loop, the hand level** (owner, 11 Dec, the coffee shot: "His
  fingers are still bent outwards. That's not humanly possible"): the palm faces the mug, the thumb is up, the index
  and middle fingers go through the loop and curl toward the mug, the loop's top rests on the index and the thumb
  presses on it; the fingers that do not fit curl under it (`hands.handle_grip`). A thing held round its body (a mug,
  a can, a bottle) grows with a wide hand (`workdesk.size_hand`), so a wide mitt still has room in the handle. **check**
- **Collars, lapels and a tie turn with the body** (owner, 14 Dec: "they look like collars facing the camera
  straight, but they're actually on their sides", "the tie in some scenes appears above the coat", and the jacket
  "misaligned" round a T-shirt). A suit's V, its lapels and tie, a jacket's or an open shirt's opening lie on the
  clothes' front (`figure.outfit_torso`'s `front`): placed by width across the chest, not by angle; on a straight
  roll line from the throat to the button (or the chest's most forward point), never over the shoulders' flat top;
  hanging straight down below it; flatter than the torso (`FRONT_FLAT`) and a little inside its depth
  (`FRONT_IN`), so a turned figure shows the V inside its outline, not along its edge. Turned away from the front
  the near lapel covers its half of the V and the tie behind it (`LAPEL_COVER`). Check: `figure.front_problems`
  (in `python -m motionkit.figure`, with a self-test that the old placement is caught), every front outfit on
  four builds, three poses, yaw 15 to 165. Test each remark on its own frame, cropped 4x.
- **A suit's front is three flat shapes: the shirt's V, the tie, the lapels** (owner, 14 Dec: "his tie appearing on
  top of his coat", then of collar rings and points: "so confusing ... can we simplify those"). No collar rings,
  no collar points, no knot shading. The tie is never wider than the V and ends where the lapels meet
  (`tie_outside`, in `front_problems`); turned away from the front the V narrows (`V_SIDE`) and the near lapel
  covers it, so a side view is the jacket and one lapel.
- **Side on, the shoulder slopes from the neck; the arm hangs under it** (owner, 14 Dec: "not forgetting the shapes
  of shoulders"). Seen from the side a hanging arm's top sits under the slope from the neck (`SIDE_CAP_DROP`), the
  shoulder rows are broad but shallow (`SHOULDER_D`), and the neck's base is cut nearly flat into the torso
  (`NECK_BASE`): a sleeve dome level with the neck's base, with the neck's round end dipping beside it, read as a
  front neckline on a side view. Check: `figure.shoulder_problems` with a self-test.
- **A party hat sits on the crown, small** (owner, 14 Dec: "on their foreheads"). Use the kit's hat
  (`hat='party'` or `hat=dict(kind='party', color=...)`): seated on the top of the hair (`crown_top`), sunk
  `PARTY_SINK` into it, about a third of the head wide. Never paste a cone at a fixed offset over a face.
- **A hand is ONE 3D hand: its palm, knuckles and fingers agree** (owner, 13 Dec: "His hand looks pointing for top
  and diagonal, and his fingers are totally horizontal. So her hand orientation is not matching the fingers
  orientation" and "We need to deep dive into the human kit to holding objects"). The old grip drew a flat mitten
  in one direction and finger rings round the mug in another. Now a held thing is drawn with `motionkit.hands`:
  one rig (palm plane, knuckle line, three-jointed fingers in human ranges, an opposing thumb) whose grip is solved
  from contact (the thing is put against the palm, then each finger closes joint by joint until it touches), drawn
  in 3D as one mass with no outline. A pen is held the way people write: the hand rolled over on its edge, the thumb
  and the index finger on two sides of the barrel, the middle finger under it, the point down and in plain view past
  the fingers (`workdesk.pen_problems`; it used to stand between straight fingers with its point hidden). Round an upright mug or can the hand is level, the thumb up. `hands.problems`
  fails a finger that leaves the knuckle line or its bend plane, a joint past its range, a part inside the thing,
  a palm off it, too few fingers or no thumb touching, a hand more than 25 degrees off level round an upright thing,
  and a wrist bent past its range; `--check` proves it catches the 13 Dec frame (hand tilted up 40 degrees over
  level fingers) and four other broken hands. Review a new grip on `--grips` (five views, each with a 4x crop)
  before any film uses it. **check**
- **A grip is solved once, in the hand's own frame.** `Hand.close`, `fit` and `close_thumb` remember what they found
  for that hand on that thing, so a moving arm costs no new solving and the fingers can't change their grip from a
  rounding on the way. A shape of your own with only `sdf()` and `pts()` works too; give it a `key()` to be remembered.
- **A held thing is cut by the body where the body is in front** (owner, 14 Dec: "some hands in front when should
  be behind, some mugs in front when should be behind, arm"): a held thing and its hand are drawn after the person,
  then every pixel is traced against the sleeve, both arms, the torso and the head (`workdesk.body_shapes`, a little
  thinner than drawn) and the drawing is masked out wherever one of them is met first (`hands.cover`). A whole-piece
  layer order cannot do this: the forearm is in front of the mug at one end and behind the hand at the other.
  `workdesk.cover_problems` fails a held thing drawn over a body part in front of it; `--check` proves it. **check**
- **A sleeve's cover shape ends where the drawn cuff ends, and the hand turns on a round wrist** (owner, 14 Dec:
  "I still see some white stuff ... It is a mistake in the shapes ... Maybe we should need like a round pivot
  area"): the sleeve shape that cuts the hand is cut flat at the cuff (a round end past it cut a white crescent out
  of the hand where no sleeve was drawn), and the hand has a rounded wrist (`Hand.wrist_box`) that joins the palm
  inside the cuff, so the hand comes out of the sleeve with no gap, corner or notch at any angle.
- **The hand that holds a thing is as big as the other hand** (owner, 14 Dec: "His right hand is smaller than his
  left hand"): a closing hand with real proportions covers about 0.6 of the figure's mitten, so the held 3D hand and
  what it holds are drawn `workdesk.HAND_3D` (1.3) times the build's hand length (`held_len`). `hand_size_problems`
  fails a held hand outside 0.8 to 1.25 times the mitten's area for every build; `--check` proves the old size is
  caught. **check**
- **No chair spoke under a shoe** (owner, 11 Dec: "The chair foot is in front of the shoe. It's kind of weird"): the
  five-star base turns so one spoke points straight forward between the feet and the next two pass outside them.
  `check` fails a spoke within half a shoe's width of a shoe on the floor; `--check` proves it. **check**
- **What stands on the desk is drawn after its top** (owner, 11 Dec: "The monitor jumped to be behind the table"):
  the monitor, its stand, the keyboard, a laptop and the things on the desk are always drawn over the top. `check`
  fails any of them drawn under it; `--check` proves it on the orbit shot's frame. **check**
- **No sliver of the room between an arm and the body** (owner, 11 Dec: a light spike by the wrist): at a desk the
  arms rest against the sides, and a hanging arm behind the body gets the cloth between it and the body
  (`rig.arm_web`, `figure.up_fn`). `workdesk.arm_gaps` finds room seen between the shoulders and the elbows while
  the front shows; `--check` fails it in every build and view and proves it on the old drawing. **check**
- **A same-coloured arm gets two straight lines, only where it crosses** (owner, 11 Dec: "an inner really thin
  border just to differentiate the arms from the torso, but just where they intersect"; then "we just need the arm
  shape, not the round of the elbow or the shoulder. We just needed the two straight lines ... when an arm is
  folded, we also need a line to divide upper arm from lower arm"): `figure.seamed` draws only the two long sides
  of a sleeve (or a forearm), a little darker than its colour (`SEAM`, `SEAM_TONE`), clipped to the torso's outline
  or to its own upper arm when folded over it, and kept on the part itself. Never round a shoulder or an elbow. A
  bare arm over a shirt has none. Every person in every film.
- **A top worn over trousers hangs over the waistband** (owner: "shouldn't her coat or jacket be above her pants and
  not inside her pants?"): a jacket, a hoodie, a sweater, an open shirt and a suit end below the waist
  (`figure.UNTUCKED`, `hem_drop`), over the trousers, with no belt showing; a tee, a tank top and a long sleeve end at
  the waist. Every person in every film.
- **Long hair hangs behind the shoulders** (owner: "her hair is in front of her body"): its hem runs on below the
  shoulder line, hidden by the torso, and the hanging part is a step darker than the hair on the head; a hem level
  with the shoulders reads as hair lying on them.
- **An open top shows the tee ending above its own hem** (owner: "the jacket and the t-shirt limits should not be
  the same"): the tee is tucked at the waist and the trousers show between the fronts down to the jacket's hem.
- **A woman's torso has a bust and a waist** (owner: "her torso is too large ... we didn't create the concept of
  breasts in the human kit"): women in the cast are built with `bust=1` (`pop_variant`), a round bust from the side
  and a narrower waist from the front.
- **No rosy cheeks by default** (owner: "the little red shade in the cheeks of all characters should go away ...
  only ... on specific situations, like kids"): a face blushes only with `blush='always'` (a kid) or in a strong
  moment (an expression with blush .9 or more).
- **No seam into the shoulder, no dark collar under hair, no spikes at a hem** (owner, on a news anchor): an arm's
  seam starts below the shoulder joint (`SEAM_START`); a jacket has no dark band along the shoulders (it read as a
  shadow cast by the hair); a jacket's skirt never flares into points, and seen from the front it is not drawn.
- **A hand round a mug lies level beside it** (owner: "her hand orientation is not matching the fingers
  orientation"): the wrist bends (`WRIST_BODY`) so the back of the hand, the knuckles and the fingers round the
  mug read as one grip.
- **Fingers curl inward round what they hold** (owner: "His fingers are bent outwards instead of inwards. The way he
  holds the mug is totally wrong"): a mug is held round its body with the fingers wrapping the far side and the
  thumb on the near side (`workdesk` grip `'body'`); on a flat brand the fingers are one mass with the hand,
  told apart only by a hairline groove (owner: "heavy borders where the fingers should be a continuation of his hand").
  Look at a 4x crop of every hand that holds something.
- **Hands on keys curl onto them** (`'type'` hand shape): seen from behind and above, a flat hand stood up past the
  keyboard like a raised palm.
- **The camera is the same for people and props**: the people are drawn orthographic with a yaw and a pitch, so are
  the props; a picture on a turned screen is one affine map (`workdesk.on_face`), exact, and never shimmers.
- **A thing stands on its line, hangs from its top, or lies flat, and nothing in it floats**: a part that is held (a
  lid, a backrest, a lamp arm, a spring) touches what holds it. `python -m motionkit.props --check` measures every new
  prop in every state it lists (no part more than 1.5 px off the floor or into it, nothing outside the box it returns).
  A thing that opens shows what was behind it and keeps what was in it: the hinge under a lid, the bowl in an opened
  microwave, the clothes in a pulled drawer. **check**

## Places (scenes)
- **A person at a computer can use it** (owner: "the monitor is facing us ... and the user is beside the monitor. It
  makes no sense. How the fuck the user is using the computer?"; "It's not even a table, it's just a line"). The
  person faces the screen: turn the monitor toward them, in perspective (the far edge shorter, never a tilt: "the monitor looks
  tilted"; `late-night-desk`: `TURN`, and a film draws its picture with `with DESK.on_screen(ctx) as sc:`). A warp is one smooth map clipped to the
  true outline, never a picture cut into strips: strips shimmer when the camera moves (owner: "why is the monitor
  shaking?"), put the keyboard between them and it, a chair at their back; a desk is a piece of
  furniture with a top, a front, an end and a floor under it, never a band across the frame. A shelf has brackets,
  books with spines (bands, a label, one leaning, a stack lying flat) and a plant with a pot, soil and real leaves.
- **Things on a table stand on its top, side by side** (owner, on a desk: "the coffee mugs ... are like just placed
  on top of each other. We should probably be more careful on where we place objects on top of tables"). A desk seen
  from the front shows its top as a plane (`late-night-desk`: `A['top']`, between `desk_y` and `desk_y + top`); every
  foot is on that plane, a thing further back stands higher on it, and two things never overlap unless one is
  clearly in front. A monitor stands on a foot on the desk top, joined to the screen by its neck ("the monitor
  stand looks disconnected"), and the neck goes behind the screen, never over it ("The monitor stand is in front of
  the screen, not behind the screen"): draw it before the screen so the screen hides its top end, and stand it on a foot with a
  thickness (a flat plate with a front edge), not a bare oval ("You just use a simple oval as the base"). A thing fades in only while the dial moves, never rests half-faded.
- **A held thing is gripped, not balanced** (owner: "he's not holding the coffee mug. The coffee mug is just placed
  on top of his hand"): place the prop from `figure.grip(rig)` (a mug's handle in the palm) and close the fingers over
  it with `figure.hand_over(ctx, rig)`; a mug, can or bottle held by its body is centred on the palm, big enough to
  hide it, and `figure.wrap(ctx, rig, box)` lays the fingers across its front, every finger inside its outline (owner:
  "the hand is trespassing the mug shape"); a hand that presses a button lands on its cap at the bottom of the move and
  stays there (`props.push_button`, `top` anchor).
- **A button that is pressed is a real button** (owner: "a deploy button that it is terrible design ... We already
  made other 3D buttons before in 2D"): `props.push_button` (a collar, a cap shaded round its side, a bevel, a
  highlight, a label plate), never a flat rectangle and an oval.
- **A door is square at the bottom** where it meets the step or the floor (owner: "the door on the house is rounded
  at the bottom"); round only the top corners, if any. A house in a story beat gets detail: roof tiles, a chimney, a
  step and a lamp at the door, framed windows, a yard (`buildings.house`; owner: "the house is too simplistic").
- **Reuse a place before you draw one**: `python -m motionkit.scenes <words>`. A place another film could use goes
  into `scenes/`, not into the film. **check** for the scenes themselves (`python -m motionkit.scenes --check`)
- **One idea per scene**, and two shots in a row change the scene or the framing.
- **A film has a home scene** that the chorus or the main point comes back to; every return raises its dial.
- **Escalation is a dial**: one eased number from calm to wrecked, never two drawings swapped.
- **People go on anchors**, at the scene's `person_h`, and keep their size from scene to scene.
- **A place is a world, not a slide**: words sit on its screens, boards and mugs. A scene writes no words of its
  own, so one scene serves every language.
- **A place lives**: something in it moves on its own (a light, steam, blinds), so a held shot never freezes. **check**
- **Every scene works in 16:9 and 9:16**, and every framing stays inside the drawn place. **check**
- **Things people stand under clear their heads**: an awning, a canopy, a shelf or a sign over a counter sits above
  the tallest cast member plus a hand, so the person stands under it and is not cut across the chest by it.
- **A vehicle that backs up to a door stops beside it**, not in front of it, so the people at the door stay in
  sight; mirror the drawing (a `flip`) rather than hiding the action behind the truck.
- **Things beside a road stand beside it**: a sign, a light or a billboard stands on the verge, outside the road's
  edge at its own floor height (`night-drive.road_x(y, side, gap)`), never on the asphalt (owner: "the road sign is
  invading the road").
- **The driver sits on the same side of the car in every view**: left-hand drive unless the story says otherwise, so
  the driver and the wheel are on screen left from behind (`night-drive.car_rear`, `wheel=-1`), on screen right seen
  from the hood (`car-seats`), and the wheel is on the left in the driver's view (`car-dashboard`). Check every shot of
  the car side by side before a render (owner: "the guy is on the right side of the car, but the steering wheel is
  still on the right side").
- **A car is a real car from every angle**: its rear shows tail lights, bumper, plate and exhausts; inside, the gauge is
  seen through the top of a real steering wheel (spokes, rim, grips); the people sit in seats, not in a dark box. A prop
  that stands for a machine (a database) gets volume, gloss and parts, not a flat outline (owner: "the car from all
  angles, the wheel, the db need work").
- **A solid object is one colour, shaded**: a button, a cap or a drum is one fill with a gradient across its side, a
  bevel at its rim and a soft highlight, never a separate band of another shade across it (owner: "the brake button has
  a horizontal stripe ... it should be just one color with a shade and a bevel").
- **Build a place from the kit's parts**: vehicles (`motionkit/vehicles.py`), buildings and street furniture
  (`motionkit/buildings.py`), furniture and things (`motionkit/props.py`). Each takes the point on the ground under its
  middle, returns anchors (where a driver, a visitor, a cup or the film's words go) and writes no words. A new part
  goes into its module with a line on the module's sheet (`python -m motionkit.vehicles --sheet`, `buildings`, `props`).
- **Sizes come from a person**: a front door is taller than the person who uses it (a house is about 3.3 persons
  wide), a car is about 2.5 persons long, a bus about 5, a street lamp about 2.3 tall, a bus shelter 1.35. Set the
  scene's `person_h` first and size everything from it, so the cast fits the door, the seat and the car.
- **Traffic keeps right**: seen from across a road, the near lane runs to the right and the far lane to the left;
  a bus on the far side shows the camera its side without doors (`bus(side='street')`), and the driver of a car that
  points left is on the camera's side.
- **One vehicle, one size in every view**: the side, front, rear, three-quarter and top views come from the same
  numbers. Draw `car_front` and `car_rear` at `vehicles.width(kind, L)`, and use `car_angle`, `bus_angle` and
  `truck_angle` for anything between. **check**
- **Wheels roll as far as they travel**: pass the distance travelled as `roll`; an angle view moves by
  `d * anchors['ahead']` with `roll=d`, so its tyres neither skate nor spin. Every wheel touches the ground line.
  **check**
- **Traffic queues like traffic**: cars at a light come from `vehicles.Lane`, never from a block of cars moved as one.
  They stop at the line with a gap, move off one after another, never stop in the junction box and never overlap
  (`vehicles --check` QUEUE; `junction-above`). **check**
- **A sign on a vehicle reads the right way**: write on a truck seen at an angle under `ctx.transform(a['sign'])`.
  Never mirror a side view that carries words.
- **Nothing in a crowd of things is half there**: a vehicle or a guest that the dial brings in is fully in or fully
  out when the dial rests, and eases in only while the dial moves (`road-trip`, `city-street`: thresholds in steps).
  Use `scenes.come`, `scenes.pieces` and `scenes.arrive`; `python -m motionkit.scenes --check` turns every dial and
  finds what pops or rests half there.
- **A sky is a sky**: it is never mixed with a warm main colour (blue and orange make mud). `scenes.tone('sky')` keeps
  its own hue in every brand, `scenes.deep_sky(k)` darkens it, and the check fails a grey-brown one. **check**
- **Evening goes by way of gold**: from day to night in one straight mix, the sky turns grey half way. Use
  `scenes.hour(h)` (0 day, 1/3 gold, 2/3 dusk, 1 night) or `light.day`. **check**
- **Night falls on everything**: when the sky goes dark, the walls, the trees, the fence, the road and the cars sink with
  it, and only what is lit glows (`lit=` on every building and prop that stands outside, `buildings.at_night(col, lit)`
  for a scene's own shapes). A window seen from the street shows the room behind it, not the sky
  (`props.window(outside=True)`). **check**
- **Everything stands on its wheels or feet**: the shadow lies at the ground line, under the wheels, and nothing (an
  engine, a wing, a bag) hangs below it. **check** for the vehicles
- **One cloud, one moon, one set of background people** for every place: `amb.cloud`, `amb.crescent`, `extras.stander`
  and `extras.sitter` (a neck, shoulders, hair that is a shape, a seat that carries them). A scene that draws its own
  ends up with three balls and a pin. A moon that fades is one shape faded once, never a disc with another over it.
- **Things that come one by one are timed by the kit, not by hand**: `clamp(dial * 3 - i)` leaves one of them half there
  wherever a film holds the dial. Use `scenes.pieces`; the check names the line. **check**
- **A dial never sets a speed**: `t * (1 + dial)` looks right in a sheet and at second 3, and a minute into a film it
  throws clouds, beams and blinking lights about as the dial turns. Mix two motions of fixed speed,
  `C.mix(f(t), f(2 * t), dial)`, and stop a turning thing by fading to a still one (`laundromat`'s drums).
- **A moving road moves everything by one number**: the distance travelled turns the wheels, runs the dashes and
  slides every layer at its own share (`road-trip`: far land 0.04, houses 0.3, the verge 1, the near bushes 1.7), so
  easing that one number stops the car and the world together.
- **A scene's own geometry is not an anchor**: `layout()` returns the anchors a film uses; anything else the scene
  needs goes into `A['_']`, which the check and the films leave alone.
- **A dark room is lit, not dimmed**: draw the room in its colours, lay the night over it, then open it with the
  light that the story switches on (`on-call-bedroom`: the phone's glow reaches the whole room).
- **A seat is anchored at its top, and people sit with the scene's `sit()`**: a scene with seats gives the middle of
  each seat's top as the anchor and `sit(name, build)`, which returns the point and height for
  `figure.person(..., 'sit-chair')` so the hips rest on it whatever the build.
- **Only the cast has faces**: the people a scene draws on its own are seen from behind, bowed over a phone or a
  magazine, under a cap or an umbrella, turned away, or too far off for a face. A standing extra never stands in front
  of an anchor where the cast sits or stands.
- **Someone further back is smaller**: a person on an anchor behind the main one is drawn at that spot's own height
  (`beach` `shore_h`, `classroom` `pupil_h`), never at `person_h`; walkers on a path shrink toward the eye's level.
- **What is in front of the cast hides only what is behind it**: a tablecloth over the knees, a chair's back over a
  seated back, nothing over a face.
- **Put a person where the scene says**: on a seat with that scene's `sit(name, build)`, on the stairwell's flight
  with `on_stairs()`, down the supermarket aisle with `aisle(u)`, never by eye. Seen from the side, a shorter build's
  feet hang on chairs made for the default build: use the kitchen's `sitters=` with `sit(..., fitted=True)`.
  Two people on the laundromat's joined seats: `a, b = scene.pair(left, right)`, then `sit(a, left, beside=right)` and
  `sit(b, right, beside=left)`; two broad builds sit one seat apart (`seat_end`, and `back(end=True)`), measured by
  `seat_check()`. A child climbs the stairwell with the same `on_stairs()`: its hip comes down where its leg falls
  short of a step (`stairs_report` checks pop-leo).
- **Original places only**: no real company's office, logo, product screen or keynote look.

## Templates (one film, many versions)
- **Every value that changes is a field** in `template.json`, with a default and a limit (letters, a range, a file
  kind, a length in seconds). The film reads it from `template.load()`. A row past a limit stops the batch before
  anything is rendered. **check**
- **Every version passes the film's checks before any version is rendered**, and two rows never share a file
  name. **check** (`python -m motionkit.batch`)
- **Test the extremes first**: a row with the longest and the shortest value of every field, the darkest and the
  lightest colour, on a contact sheet, before the real data.
- **Text on a colour from the data stays readable**: it takes ink or paper by contrast (`S.on(name)`), and a logo
  on that colour sits on a paper tile.
- **Sizes that follow a count are capped**: one bar, one row or one name looks as good as many.

## Process

- **Check playback after the last edit.** A change can invalidate all drawn frames. If one worker draws
  slower than the film plays, prepare the frames before review. Under a one-worker limit, keep the
  background pool idle and request missing frames one at a time through the player. Check the frame
  counter during normal playback across cuts and after a seek. A fast response to a still proves little.
- **A film over 20 s has at least one designed seam** where the place or the story turns (craft SEAM FLOOR check).
  **check**
- **The live preview never plays the picture in chunks under the music.** After a jump, or on a stretch not drawn yet,
  the sound waits ("buffering") until 0.6 s of picture is ready; the server pre-draws from where the page plays, and
  keeps frames in ~/.cache/motionkit-live across restarts when nothing changed (owner, 14 Dec: "When I click in a
  specific section ... The music plays, but the video is not playing smoothly").
- **Reuse before you draw.** Search the kit first: `python -m motionkit.catalog <words>`.
- **Harvest after every film.** What another film could use (a character, a prop, a layout, a motion, an effect)
  moves out of the film into the cast file or `motionkit/`, with a one-line description. `python -m motionkit.catalog
  --missing` lists what has none: a drawing without a description is one the next session will not find.
- **A quick pass before the long one.** The motion check draws and finishes (`post()` included) a small frame every
  quarter second, so a frame that crashes shows in seconds, not after a long render. **check**
- **A new name in the kit can hide a film's own.** Films and their helper files often `from motionkit.core import *`;
  a new function there with a film's name (a `stretch` did) replaces the film's version. Before adding a name to
  `core`, search the examples for it (`grep -rnw <name> examples/`), and run every example's `--check`.
- **Write down what each shot must do.** Every beat of the storyboard that is about timing or travel (this lands
  before that, the car drives right, the logo stays whole, the prop stays put) goes in the film's `EXPECT` list
  (`motionkit/expect.py`), so `--check` proves it again after every change. Tag what has no words with
  `core.log_box`. `python -m motionkit.expect film.py` lists the tags. **check**
- **Look before you render**: the cast sheet, then a strip of frames per shot, then the whole contact sheet.
- **A new widget is looked at in three kinds of brand**: a flat one, a neon one on black, and one with ink outlines. A
  shape that is only filled, or only stroked, can vanish in one of them: the metal bow of the padlock did not show in
  any brand until it was looked at (21 Dec). `python -m motionkit.widgets --check` finds a crash or a box out of
  place, never a missing part.
- **A sheet for a person is several short, wide pictures**, one subject each, never one tall one (owner, 14 Dec: a chat
  shows a picture as wide as the screen and does not zoom into a tall one). `--sheet out/sheet.png --parts` cuts a
  film's sheet between its rows; `python -m motionkit.sheets out/any.png` cuts any other sheet of the kit.
- **One change at a time**, and compare before and after with the same frames.
- **Every remark becomes a rule here or a check in code**, in the same change as the fix. A fix that lives only in
  one film comes back.
- **The agent cannot hear or watch.** It says what it could not check, and a person watches every final render.
- **Preview live, render once.** A person reviews the film in the live preview (`python -m motionkit.live film.py`:
  it plays in a browser in seconds, nothing rendered; the frames are drawn on demand at half size, the whole sound in
  sync, the fades, the shots marked, and a saved change reloads it at the same moment). Every round of remarks is
  fixed and shown there. The 1080p master and its small copy are rendered only after the person approves the film in
  the preview: a full render with its checks and forensics takes many minutes. Give them the link to the live page.
  Only when they cannot open it (away from that computer, on a phone), send a quick MP4 of the same thing
  (`python -m motionkit.preview`), the file itself with the reply. A preview is never a delivery.
- **Deliver two files**: the 1080p master and a copy small enough to send (`--max-mb`).
- **The same frame is the same pixels in every process.** Frames are drawn by several workers, so anything random
  takes a seed that is the same everywhere: a number, or `zlib.crc32` of a string. Never Python's `hash()` of a
  string (it changes with every process: a hand-drawn title wobbled differently in each worker until 15 Dec), the
  clock, or an unseeded `random`. Two runs of a contact sheet are byte for byte the same.

## Music beds

- **Every demo has a quiet music bed.** A demo or example film with no song of its own sets `BED` (owner's review:
  "a low, cozy background music, very light, very low, just to give some feeling"). The bed is synthesized in code
  (`motionkit/music.py`: soft keys, a pad, a round bass, a sparse tune, brushed hats, a soft room), so it is MIT like
  the kit and needs no service or credits. With nothing else on the track it is mixed to `BED_LUFS` (-24), far under
  a song's -14; under a voice or a song it sits `gain` dB below them. Moods: cozy, warm, bright, dreamy.

