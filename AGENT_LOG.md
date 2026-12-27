# Agent log

Newest entry first. Every agent reads this before starting and adds an entry when it stops (rule in `AGENTS.md` and `CLAUDE.md`).

## 2026-12-27 10:09 BRT · Codex GPT-6 · Board eraser (#1)
- Use [erase_board](motionkit/lines.py) for the old drawing only. Paint the surface first, freeze the old marks at one time and add fresh ink afterwards. The default leaves a 6% trace. A zero trace leaves a clean surface.
- All 253 tests passed, including [eight eraser checks](tests/test_erase_board.py). All 408 repeated frames matched across 24 setups. A flat cover changed 9,036 background pixels on six small boards. Clean erasure changed none. The napkin surface, pen pressure and film review remain open. Local main only.

## 2026-12-27 09:16 BRT · Codex GPT-6 · Conditional random draws (#21)
- The [random check](motionkit/craft.py) now catches conditional expressions, short-circuit reads and skips inside nested or alternate branches. It leaves fixed loop-index choices and per-item generators alone. Existing films and effects are unchanged.
- The full run passed 243 of 244 tests and found a false warning on balanced tree placements. After handling equal draws inside arithmetic, all 11 affected tests passed, including [nine regression cases](tests/test_random_branches.py). Detection rose from 10 to 65 of 65 planted hazards. All 60 steady examples stayed clear. Craft, catalog and identity checks passed. This covers source patterns only. Check actual motion with the intended timing before a film handoff. Local main only.

## 2026-12-27 08:39 BRT · Codex GPT-6 · Outline caption fit (#4)
- The optional [caption layout](motionkit/lyrics.py) accounts for accents, outlines, shadows and the largest size of a moving word. Use fit_ink=True with upright plain or outlined words that pop or grow. Existing layouts keep their settings.
- All 236 tests passed, including [seven caption checks](tests/test_caption_ink.py). On 384 paired frames the number with overflow or overlap fell from 372 to zero. Catalog and identity checks passed. Review legibility in a real shot before adopting it. Local main only.

## 2026-12-27 07:26 BRT · Codex GPT-6 · Coloured pencil (#29)
- The [recipe](styles/coloured-pencil/style.md) and [brand](styles/coloured-pencil/brand.json) select a new [drawing manner](motionkit/manners.py). One 36 KiB tile supplies the strokes. The second pass adds shade. The other styles are unchanged.
- Of 229 tests, 228 passed initially. A slide changed a few pixels. After correcting the sampling and lightening the outline, all [five pencil checks](tests/test_pencil.py) passed. The motion check measured 0.00 for slides, 4.82 for camera pushes and no jumps during growth. The sample sheet drew all nine panels. Catalog and history checks passed. Review the recipe on a phone before using it in a film. Keep wet mixing separate. Local main only.

## 2026-12-27 06:58 BRT · Codex GPT-6 · Readable flip boundaries (#27)
- [Day and night](motionkit/daynight.py) now checks both sides of each ink flip. If black or white is insufficient, the paper moves just enough. The text-free cut still crosses its original midpoint. See the [regression tests](tests/test_looks.py).
- All 224 tests and the scene, catalog and history checks passed. Across 78 styles only Handheld green changed in the comparison. Its edge ratio rose from 4.47 to 4.50. Leave the scene lamp controls as they are pending the separate art direction decision. Local main only.

## 2026-12-27 04:43 BRT · Codex GPT-6 · Linked timing suggestions (#32)
- The optional [shot planner](motionkit/readplan.py) suggests frame placements within chosen windows and preserves locked reveals and linked offsets. See the [worked example](docs/READ-PLANNING.md) and [independent tests](tests/test_readplan.py). Existing films and reading checks are unchanged.
- All 219 tests passed. Across six frame rates the example held 1,050 legal placements and rejected 1,050 shortened shots. Catalog and history checks passed. Review each proposed hold on a real shot before adopting it. No release.

## 2026-12-27 03:43 BRT · Codex GPT-6 · Exploded view (#34)
- Added [exploded views](motionkit/widgets.py) with curved travel, a reversible stagger and labels that track a moving part. The [usage guide](docs/EXPLODED.md) covers the drawing contract and timing. Existing films are unchanged.
- An original switch returned to the same pixels after 121 frames. All 208 connectors reached their anchors and seven out-of-order seeks matched. A test inherited a preview scale from another test. The other 209 passed, then all ten widget tests passed after isolating that scale. Review phone-size label spacing before film use.

## 2026-12-27 03:05 BRT · Codex GPT-6 · Tone plates (#36)
- Added a [PNG tracer](motionkit/trace.py) for reusable tone plates. Read the [usage and rights guide](docs/TRACE.md) before choosing an input. Existing films and the gallery are unchanged.
- All 200 tests passed. On an original radio fixture, all 102,400 pixels matched the four-tone reference. Flat and dotted fills preserved the same silhouette across 20 frame pairs. Review the treatment on a phone before choosing it for a film.

## 2026-12-27 02:55 BRT · Codex GPT-6 · Isometric boxes (#5)
- Added [a 30° camera and box drawing](motionkit/iso.py) for flat, opaque scenes. Aligned cubes use a simple sort. Mixed boxes use the overlap order and clip across cycles. Shared edges keep their coverage.
- The suite passed 184 tests. After refining seams, all nine [isometric checks](tests/test_iso.py) passed. A 64-scene ray comparison found zero errors in 581,091 interior pixels. Next, try the helper in a moving scene before choosing the style. No existing films or gallery files changed.

## 2026-12-26 21:10 BRT · Codex GPT-6 · Review history
- Restored the earlier storyboard and preview checkpoints for the [storyboard](motionkit/storyboard.py) and [frame checks](motionkit/render.py). The later handoffs record the decisions after review.
- Private film files remain local. No gallery release is required.

## 2026-12-26 20:34 BRT · Codex GPT-6 · Motion checks after live review
- Added [contact and playback checks](docs/RULES.md) and [review prompts](docs/REVIEW.md) for turning accessories and held objects. The approved private master passed all 5,441 frames and both sync checks.
- Stopped the player and moved its two drawing caches to Trash. Retain the private project and masters. No gallery change.

## 2026-12-26 20:13 BRT · Codex GPT-6 · Live preview playback
- Cold frames drew below real time. Prepared all 5,441 frames through the existing single worker and added a private cache preparation script for future edits. Verified 30 fps across cuts and restored the paused position.
- Keep the player open for review. Warm changed versions before handoff. No engine change or master render.

## 2026-12-26 20:03 BRT · Codex GPT-6 · Private film prop contact
- Aligned the earcups with projected ears and tucked both handle roots behind the tapered mug wall. Kept both fixes in the private film and recorded the contact checks there.
- Sampled 363 frames across 81 shots with zero findings. Visually checked head turns and the coffee sequence. Left the on-demand preview open for review with one drawing worker. Hold the master.

## 2026-12-26 19:47 BRT · Codex GPT-6.3 Astra · Source handoff
- The [timing notes](docs/AUDIO.md), [type controls](motionkit/kinetic.py) and [reading checks](docs/READS.md) are ready for integration. Keep the style example and real-film review open. No gallery release.

## 2026-12-26 18:26 BRT · Codex GPT-6 · Private music video preview
- Checked 81 shots and 5,441 frames with two human rigs, a fixed product badge and timed lyrics. Applied the independent review fixes for the field reset, stamp placement and reaction cut. Verified cached playback in the browser.
- Left the live player open for review. Hold the master for approval and stable temperatures. Use one worker when a slot is available. No engine changes.

## 2026-12-26 17:42 BRT · Codex GPT-6 · One read at a time
- Added [optional shot holds](docs/READS.md), tagged visibility and stillness checks, and per-shot notes on contact sheets for [#32](https://github.com/programad/motion-kit/issues/32).
- All 19 available quick checks passed, including [nine new tests](tests/test_reads.py). The optional lip check needs espeak-ng. A two-shot synthetic sheet passed four tagged reads. Tune the provisional holds on an approved film before recommending them to everyone.

## 2026-12-26 16:38 BRT · Codex GPT-6 · Review group scenes at phone size
- Added [staging and timing recipes](docs/RULES.md#read-a-group-scene-at-phone-size) and [review prompts](docs/REVIEW.md) for cast changes, seated reflections, close-ups and words that carry over a cut.
- The approved local film passed frame, transition, sync and fade checks. Both exports decoded completely. Stopped the preview and moved only its temporary frame cache to Trash. Film materials stay outside Git.

## 2026-12-26 16:17 BRT · Codex GPT-6 · Private live preview
- Built one local animation in ignored storage. [Frame checks](motionkit/render.py), physical staging, timing, pace and transition checks passed. The revised cut scored 26/30 in independent review.
- Left the local player running for the requested review. Await approval before master export. No shared engine changes in this task.

## 2026-12-26 15:58 BRT · Codex GPT-6 · Local storyboard and cast studies
- Checked a private storyboard with [Motion Kit](motionkit/storyboard.py). Zero findings. An independent written review scored the revision 28/30. Two [desk](motionkit/workdesk.py) studies passed geometry checks.
- Await owner approval of cast and board before building shots. No film render or shared engine change in this task.

## 2026-12-26 15:05 BRT · Codex GPT-6 · Kinetic type primitives
- [#4](https://github.com/programad/motion-kit/issues/4) now has [outline, knockout, window and echo](motionkit/kinetic.py), [raster and timing tests](tests/test_kinetic.py) and a [two-colour recipe](README.md#type-in-two-colours).
- Local implementation only. The dedicated style folder, style sheet, example film and approval still belong to the open ticket. Keep sample text neutral.

## 2026-12-26 14:45 BRT · Codex, GPT-6 · Repeated word cues
- [Track.find](motionkit/timing.py) checks occurrence numbers before matching. The first match at or after the requested time is number 1.
- [Synthetic regressions](tests/test_timing.py) cover invalid counts and repeated words. See the [timing guide](docs/AUDIO.md) before placing repeat cues. Changes remain local for review.

## 2026-12-26 14:09 BRT · Codex, GPT-6 · Word cue lookup
- [Track.find](motionkit/timing.py) keeps explicit accents during fallback and allows one nanosecond of rounding at the inclusive start. Exact phrases still win.
- [Regression cases](tests/test_timing.py) cover mixed spellings, decomposed accents, repeated cues and decimal offsets. Use the exact accents when choosing between similar words.

## 2026-12-26 13:50 BRT · Codex, GPT-6 · Offline word timing check
- Follow-up to [#20](https://github.com/programad/motion-kit/issues/20). Use `python -m motionkit.timing check timing/words.json --duration 90.25` with the actual soundtrack duration in seconds. See [the timing guide](README.md#how-the-picture-follows-the-music).
- `Track.slips(duration=...)` catches clipped words after offsets and handles exact threshold times. The check keeps accents intact and reports invalid spans, including one-letter words.
- All 19 offline [timing tests](tests/test_timing.py) passed with synthetic inputs. No audio, rendering or publishing. Next, review any timing warnings locally before placing shots.

## 2026-12-26 12:54 BRT · Codex GPT-6.3 Astra · Coordination on main
- Updated the shared-main instructions in `AGENTS.md` and kept the project-specific Claude workflow. Existing entries are unchanged.
- Use one writer per path and record evidence before release. No CI, publication or release. The next agent should verify current main and active claims.

## 2026-12-26 10:25 BRT · Codex, GPT-6.3 Astra · Python dependency review
- Fast-forwarded the clean main checkout to `c147ca0`. The four installed packages match the stable releases checked today.
- Kept the ranges in [requirements.txt](requirements.txt) for Python 3.10 compatibility. Recheck those ranges when the Python floor changes.

## 2026-12-25 17:35 BRT · Claude Code cloud thread, Opus 5.5 · Troupe: shoulders as a slope, not balls
- Owner: "The arm sockets look like balls." `troupe.shoulders` is now one form from the neck (chest thick) down to
  each arm (arm thin), with the arm's root at its end (`troupe.shoulder_at`). Rule added to the twenty-second remarks.
- Checked: `troupe.py --check` (nina, otto), close-up stills before and after at 0, 35, 70, 90 degrees and in actions.
  Page re-recording. Next: the owner's verdict.

## 2026-12-25 16:50 BRT · Claude Code cloud thread, Opus 5.5 · Troupe: limbs on shoulders, more detail, less blush
- Owner on the troupe preview: limbs look disconnected; some characters too simple; pink cheeks overused; the page
  did not seem to load.
- `examples/mascot-lab/troupe.py`: `shoulders()` (arms grow out of a round yoke) on Nina and Otto; detail on all seven
  (`strokes`, `tuft`, claws, soles and laces, Mimi's collar and bell, Otto's backpack, Tux's scarf and crest); blush
  only in laugh, cheer and a new `shy` action, checked in `troupe.py --check`. Rules in `docs/RULES.md`
  (twenty-second remarks).
- Player page (`motionkit/rig.py`): shows how many MB of the clip have loaded; `rig.pack_parts` cuts a clip over the
  host's 32 MiB file cap into several files the page joins (checked in `rig.check`); `lab.py` records at `LAB_FPS` (24 for
  this page, lighter).
- Checked: tests, `check_all --quick`, `troupe.py --check`, `lab.py --pops` on both clips. Not watched at speed.
- Next: the owner's verdict.
## 2026-12-25 16:22 BRT · Claude Code cloud thread, Opus 5.6 · The four example films accepted, masters stored
- The owner accepted the new Kerfuffle, One User, There's a Goat on My Car and the three Thank you versions, with their
  seams (`docs/decisions.md`, 25 Dec). The six 1080p masters are in the owner's own storage, sizes checked to the byte.
- Deleted: previews, superseded web copies and working copies. Nothing of #40 is left open.

## 2026-12-25 15:00 BRT · Claude Code cloud thread, Opus 5.5 · A troupe of seven varied mascots
- Owner: the acting of round 22 "feels right"; now variety: other animals, little monsters, little humans, tall humans.
- `examples/mascot-lab/troupe.py`: Gloop (one-eyed monster), Bramble (tall shaggy monster), Wisp (ghost), Nina (child),
  Otto (tall man), Mimi (cat, four legs), Tux (penguin). Grown whole (`anatomy.grown`) and dressed by hand; one shared
  repertoire (`troupe.Member(n).do('wave', t)`). Lab clips `troupe`, `troupe_turn`. Notes: `docs/MASCOT-RIG.md`, round 23.
- Engine: `Tube(soft=)` (feathered shade and light on grown limbs), `anatomy.swing` turns Plates too
  (`tests/test_anatomy.py`).
- Checked: tests, `check_all --quick`, `troupe.py --check`, `lab.py --pops` on both clips (none); stills and full-size
  frames looked at. Not watched at speed.
- Next: the owner's verdict on the preview; then the weakest look first (the cat's socks, the ghost's lower body).

## 2026-12-25 14:50 BRT · Claude Code cloud thread, Opus 5.5 · Demo site: own player, one film at a time, new look
- `site/` redesigned: dark page, a hero that plays a muted reel cut from every film, big film cards, study sheets that
  open twelve at a time with a "show all", and a wall of all 82 looks with a search and a viewer (arrows, zoom).
- `site/player.js`: our own controls. The owner asked that playing one video stops the others: a film that starts
  pauses every other film, every hover peek and the hero reel. Rule in `docs/SITE.md`, "The player".
- `site/demos.json`: four sheets (moves, VFX 2, lines, data reels) sat under `extra_styles` and showed as blank style
  chips; they are demos now, and `tools/build_site.py` stops a build that files a demo there (`tests/test_build_site.py`).
  The build also makes 640 px `thumbs/` of every still and style sample, so the grids load fast.
- Checked in headless Chromium at 1440 and 390 px: screenshots of every section, and a script that plays one film,
  then another, and confirms the first pauses and the reel stops. Not heard: the sound was not listened to.
- Next: the owner's verdict on the look.

## 2026-12-25 13:58 BRT · Claude Code cloud thread, Opus 5.6 · Final renders of the four fixed example films
- #40: Kerfuffle, One User, There's a Goat on My Car and the three Thank you versions are rendered at 1080p with the
  21 Dec fixes. All six files: forensics 0 findings, sound in sync, fades there, -14 LUFS.
- Going through every shot at 640 px a frame before the render found 18 layout faults that no check sees (a cream rocket
  on a cream card, a hand over an eye, labels that touched). Fixed; two new rules in `docs/RULES.md`, "Nothing passes over
  or behind a thing of its own colour" and "Labels that land one after another keep a gap at rest". New contact sheets.
- The `demos` release has the six new web copies and the demo site was rebuilt with them. The upload ran on the owner's Mac
  (a cloud box cannot upload release assets). `docs/SITE.md` said the site builds on every push: it is started by hand.
- README: the six videos are new GitHub attachments. They were dropped by script into the comment box of #40 (no comment
  posted); the files went through the browser's storage, because the page's content policy refuses other sites. Auto mode
  stopped that half way; the owner then allowed it for this one time. Ask again before doing it for another video.
- Not checked: nothing was watched or heard at full speed; stills, strips and the checks only.
- Next: nothing open here; #40 is closed.

## 2026-12-25 12:45 BRT · Claude Code cloud, Opus 5.5 · Mascots told what to do by name; soft shading
- `timeline.Repertoire`, `act_clip`, `held`, `delta`: named actions and states on a film's clock, life under them.
  `Critter.do()` / `can()`. `Canvas.soft`, `Art.soften`, `Art.form` (soft-edged shades, a body lit from above).
  Owl, bee and snail use both. New lab clip `critters_cues`; `tests/test_acting.py`. Notes: `docs/MASCOT-RIG.md`, round 22.
- Checked: tests (137), `check_all --quick`, `critters.py --check`, `lab.py --pops` on the new clip and `critters_alive`
  (none). Stills and strips looked at; not watched at speed.
- Next: the owner's verdict on the preview; then stronger or weaker shading as he says, and the same for other mascots.

## 2026-12-25 12:20 BRT · Claude Code cloud, Opus 5.5 · What an AI Rive mascot service builds
- Studied Move (frommove.com): its published `.riv` files read with the Rive parser and played in `@rive-app/canvas` 2.x.
  Findings in `docs/MASCOT-RIG.md`, "What an AI mascot service puts in its Rive files". No code changed.
- Owner's choice: learn from it only, no subscription. Next, if asked: a `life` layer under keyed `acts` fired by name,
  and soft (feathered) shading for mascots.

## 2026-12-24 19:10 BRT · Claude Code cloud helper, Opus 5.6 · Two looks: transit map, and blueprint with its patent sister
- #11: `motionkit/transit.py`: `Net` takes grid points and station names and finds the bends (0, 45, 90 degrees), the lanes of
  lines that share a stretch, the rings and a clear place for every name; `draw(k)` grows it, `train` and `ride` run on it,
  `check()` says what is wrong. New style `transit-map` (manner `transit`: white plates in a ring, a pale river behind).
- #6: `motionkit/drafting.py`: `dimension`, `chain`, `cut`, `leaders`, `stipple`, `outline(heavy=)`, `frame`, `title_block`, `solid`,
  `apart`. Two finish steps, `feather` (lines bleed) and `folds` (creases): `blueprint` has them now, so its sheet was drawn again.
  New style `patent-drawing` (manner `patent`), a folder of its own because a sample sheet belongs to one brand.
- Review pictures: `python -m motionkit.transit out/map.png`, `python -m motionkit.drafting out/sheet.png` (`--patent`), both with
  `--strip` and `--check`. The map and the humming top are invented. The overview of all built styles was drawn again (77).
- Checked: tests/ (117 before, 132 now), `check_all --quick`, `transit`, `drafting`, `manners` for the three looks, `styles`. Stills only:
  nothing was watched at speed.
- Stands: an approved film for each look. Nets are placed by hand on a grid; laying one out by itself is not built. The
  style reel shows `blueprint` without the creases until it is rendered again.

## 2026-12-24 18:05 BRT · Claude Code cloud helper, Opus 5.6 · Newspaper charts whose labels keep apart; paper that folds, a puppet on pins
- #12: names at the ends of a chart's lines open up both ways and keep their order (`craftlooks.label_spots`),
  `editorial_chart` returns where everything ended up, and `annotate(..., clear_of=)` finds a callout a clear place. Long
  numbers are printed whole and stay in the box. In River Post the callout lay on the road's line: fixed, its still drawn again.
- #13: `motionkit/papercraft.py`: `hinge` and `rise` (flaps, pop-up pages), `puppet` with `walk`, `wave`, `bow`, `stride` and
  `joints`, `lit_cloth`. `paper_layer(turn=)` keeps the shadow falling down when a card is turned. The brand's floor was the
  colour of its page, so people stood on nothing: it is a brown now (`rock` holds the old one, for River Post).
- Both styles have their sample sheets and are on `docs/STYLES.md`. Review pictures: `python -m motionkit.craftlooks out/news.png`,
  `python -m motionkit.papercraft out/paper.png`.
- Checked: tests/ (103 before, 117 now), `check_all --quick`, `styles`, River Post's own checks; its diorama, the data reel and the
  dashboard wall are the same to the byte. Stills only: no move was watched at speed.
- Stands: an approved film for each look, the topographic map of #12 and a camera dolly through a paper scene (#13).

## 2026-12-24 17:26 BRT · Claude Code cloud helper, Opus 5.6 · Open tickets checked; the brand over a day, a glitch on one hit, three hits of a drum stem
- All 29 open tickets were read against the code of today. Small missing pieces were built for #27, #18, #22, #10 and #17:
  - `motionkit/daynight.py` (#27): the brand's paper, ink and colours at any hour (`palette`, `at`), the ink that flips by
    night, lamps that come on one after another, the glow by night. Its check: ink on paper 4.5 to 1 round the clock in every
    style, no colour that jumps, and every scene with a window or a sky takes the hour. In `check_all` (`daynight`).
  - `fx.glitch_hit` (#18): one call per hit; `python -m motionkit.fx out/strip.png` draws its strip.
  - `motionkit.beats --strip` (#22): a camera punch on three hits over the onsets of the mix and the stem.
  - The sample sheet of `glass-ui` (#10); `docs/CRAFT.md` says when to use which of the two picture swings (#17).
- `docs/STYLES.md` was written again by its command: three styles were missing from it.
- Checked: tests/, `check_all --quick`, `light`, `styles`; the contact sheets of light-reel, day-reel and fx-reel are the same
  to the byte. Stills only: nothing was watched at speed or heard. No real song with a drum stem was at hand.
- Stands: which tickets can be closed is for the owner. Next on #27: the scenes whose dial already is an evening light their
  lamps with the dial, not with the hour; whether they should take the hour instead is the owner's call.

## 2026-12-21 22:35 BRT · Claude Code cloud thread, Opus 5.6 · Paying and phoning, out of an approved film
- The film of the two entries below is approved. What another film can use is in the kit, drawn with the brand's look:
  `widgets.card_machine`, `widgets.receipt(up=True)` (it rises out of the machine's slot), `widgets.receipt_drift`,
  `lines.coil` (an old telephone's coiled cord, one or two colours) and `props.handset`. Looked at in a flat, a night and
  a neon brand; `tests/test_paying.py`; all tests and `tools/check_all.py --quick` pass.
- Left in the film: its two mascots (other companies' characters), the card with a face and the jumping drummer (they
  hang on that film's own face code).
- Next: nothing.

## 2026-12-21 21:35 BRT · Claude Code cloud thread, Opus 5.6 · Six rules from the review of a music video
- The owner watched the preview of the film of the entry "Lettering that keeps its commas": seven remarks, all fixed in
  the film and written as rules in `docs/RULES.md` (Layout: no typed baseline in a container; Physical sense: one size
  table for the cast, a hand comes with its forearm, a thing leaves a box from inside, a liquid lies on the floor, a
  creature plays with the body it has).
- No engine change: the kit's own text helpers centre right, the film had typed its baselines by hand.
- Stands: preview 2 is with its owner. Once approved, its card, card machine, phone cord, receipt and jumping drummer can
  move into the kit; its two mascots stay out (they are other companies' characters).

## 2026-12-21 21:05 BRT · Claude Code cloud thread, Opus 5.6 · Lettering that keeps its commas, rooms that make way for words
- From a music video in the making (63 shots, a phone cord as the running object; the film itself is not in the kit).
- `lyrics.Block(commas=True)` keeps the commas inside a line: 'NÃO, DESLIGA' and 'NÃO DESLIGA' are opposites. An accent
  word is found with or without its punctuation. Living room: `pics=()` hangs a bare wall for words; on-call bedroom:
  `clock=(x, y)` moves the clock out of the lettering's way. Tests for the three in `tests/`.
- Learned: `forensics --draw` found 67 moves of one frame in a film that passed `--check`; nearly all came from one
  helper that jumped to 1 on a beat and only eased on the way out. A pulse on a beat swells in over the 0.12 s before it.
- Checked: `tests/`, `scenes --check` on the two rooms, `check_all --quick`.
- Stands: the film's preview is with its owner. Next, once approved: its two mascots, card, phone cord, receipt and card
  machine move into the kit.

## 2026-12-21 20:50 BRT · Claude Code cloud thread, Opus 5.6 · Mascot round 21: any number of legs and wings, always in the right layer
- Asked (owner, on round 20): legs that belong behind the body came to the front when the owl turns; make it work for any
  animal with any number of legs and wings; the eye on the turning side left too early and the beak changed size; the
  preview's music never stopped. Rules in docs/RULES.md (twenty-first remark), notes in docs/MASCOT-RIG.md (round 21).
- New `motionkit/anatomy.py`: limbs are forms in space and what is nearest is what is painted, point by point, so there is no
  order to choose and nothing flips. `drawn.Art.live` and `Art.where` let an art hold such parts. The owl's legs, tail and
  beak and the bee's legs and wings are on it; `examples/mascot-lab/beasts.py` grows seven animals whole (2 to 20 legs).
- Checks: `anatomy.wrong_layers` in `critters.py --check` and `beasts.py --check` (it found the owl's shin over her own
  toes in one dance frame, fixed); beak size, eye widths and legs under the body in `critters.drawn_right`; one sound in
  the player in `rig.check`. Mascot test 62 of 62; no pops in the seven clips.
- Recording: `rig.join`, `rig.play`, outlines written point to point (about 40% smaller), `lab.py` over all cores, `--pops` with `--page`.
- Stands: looked at as stills and strips, checked frame by frame for jumps, never watched at speed or heard. The seven animals
  are tests of the rule, not finished characters. An owl frame takes about 0.3 s to draw (0.02 before).
- Next: the owner's verdict; a hand-drawn body over a grown animal; a script layer for stories.

## 2026-12-21 20:02 BRT · Claude Code cloud thread, Opus 5.6 · Styles, scenes and effects: about sixty pops, skies, nights, people in the background
- Owner asked for a bug-fix and technique pass over the whole kit in four parallel threads; this one owned the styles,
  manners, finishes, scenes, props, buildings, vehicles, effects, lettering, moves and transitions. Rules in docs/RULES.md.
- Pops: new `motionkit/steady.py` plays every effect, word, move, seam, line, neon and comic piece and manner frame by
  frame and names what turns up or goes in one frame. About sixty were found and fixed. `kinetic.stack` cut the tilde and
  the accents off its words; `highlight` greyed the words it had not reached.
- Scenes: nothing pops or rests half there when a dial is held (`scenes.come`, `pieces`, `arrive`); skies keep their
  hue (`deep_sky`), evenings go by way of gold (`hour`), night falls on walls, trees and cars (`buildings.at_night`,
  `lit=`), a window from the street shows its room. One set of background people (`motionkit/extras.py`), one cloud, one
  moon. The plane stands on its wheels; the map, the video call, the standup and the queue were redrawn.
- Styled people: long hair, a bun and curls are one ink from every side, a pair of shoes one colour, legs too; a thing of
  a few pixels no longer stops the film.
- Late-night desk: `DESK.typist` seats the person with both hands on the keys (they stood behind the desk, legs showing
  under it) in four reels; faces and poses that switched in one frame in seven example films now ease.
- Bedroom: a real person asleep (`who=`), the duvet lies over them (`props.bed(lying=)`); it was a ball on the pillow.
- Checked: `steady`, `scenes --check` (50, both shapes), `props`, `vehicles`, `light`, `styled --check-only` (76 styles),
  `tests/`, `catalog --missing`, `render --check` on 27 example films: 0 problems. Every style's sample sheet was drawn again.
- Stands: stills and frame-by-frame checks only, never watched at speed; waiting for the owner's verdict on the before
  and after pictures. No style was marked ready. Next: icons on the `browser-devtools` toolbar; the library's reader, the
  supermarket's staff and the park's walkers still draw their own people instead of `extras`.

## 2026-12-21 20:00 BRT · Claude Code cloud thread, Opus 5.6 · The one-frame flickers of four approved films
- Asked: the owner chose "fix them, preview first" for issue #40 (Kerfuffle, One User, There's a Goat on My Car, Thank you).
- Fixed in the films, same timing and the same pictures at rest: eased faces, cards and bubbles, rolling counters,
  members that wake one after another. Two real faults: grass drawn taller than the picture as the meadow rose (goat film),
  and a wall too narrow to wrap out of sight (Kerfuffle). The lists of known findings are gone.
- Kit: `forensics --draw film.py` (pops found from the code, before any render), `core.swell`, `widgets.count(title=)`,
  commas keep their tails, wide slam words set off earlier, dips measured inside their own shot. Rules in docs/RULES.md (Motion).
- Checked: `--check` and `--draw` 0 findings on the four films, the preview files 0 findings and in sync with their songs,
  tests/ 85 of 85. Stills and strips only: never watched at speed, sound not heard.
- Stands: previews are with the owner. Next, once approved: full renders, new README videos (attachments, never in
  git), new contact sheets in docs/img, close #40.

## 2026-12-21 19:25 BRT · Claude Code cloud thread, Opus 5.6 · People: side drawing, living bodies, pen grip, people in every look
- Owner asked for a bug-fix and technique pass over the whole kit in four parallel threads; this one owned
  `figure.py`, `hands.py`, `workdesk.py`, `speech.py` and `together.py`. Rules are in docs/RULES.md.
- Heads: a drawing of their own from the side (nose, lips and chin stand out, the mouth sits at the front edge), nothing
  see-through in a turn, long hair comes round the head's edge from behind, the far eye leaves over the face's edge.
- Life: `idle` (breath, blinks, looks), `act_at` (a change of pose runs head, trunk, arm, forearm, hand; the trunk gives
  with a big arm), `blend` exact at both ends; lips close on m, b, p and lead the sound.
- Hands: the pen is held the way people write; a held thing draws 2 to 3 times faster, the same picture to the byte.
- People take the brand's drawing manner by themselves (`person`, `lie`, the desk, pairs); people on the floor were not
  drawn at all in styled looks.
- Speed: a dance turn is planned in 4 to 28 s (was 22 to 125 s), the same plan; the desk and pair checks run side by side.
- Checked: `motionkit.figure` (all parts), `workdesk --check`, `together` (24 moves), `speech`, `moves`, `animals`, `cloth`,
  `light`, `framing`, `robots`, `styled --check-only`, `tests/`: 0 failures. The contact sheets of the 17 example films
  with people were compared with the kit of before. Stills and strips only: motion was not watched at speed.
- Stands: waiting for the owner's verdict on the before and after pictures. Next: long hair still takes two inks in some
  styled looks (told the styles thread); a walk with follow-through in the arms and hair.

## 2026-12-21 19:05 BRT · Claude Code cloud thread, Opus 5.6 · Mascot round 20: a front and a back for every animal, engine faults, a lighter live page
- Asked: improve the kit with what was learned and fix its bugs; this thread had the mascots. Rules in docs/RULES.md
  (improvement pass), notes in docs/MASCOT-RIG.md (round 20).
- Engine: seven faults fixed (464a12c). New `motionkit/turn.py` (forms in space, outlines for any direction, clips that
  open little by little); `drawn.Art` takes functions of the pose as shapes. `RecordCanvas` writes a moved outline as a
  matrix and `rig.pack` squeezes the page's data; the player shows the picture first on a phone.
- Mascots: the bee (`bee.py`) and the snail (`snail.py`) drawn for every direction; owl: near eye inside the head,
  back of the head, far wing behind the body, tufts swept back. Poses carry `yaw` and `gaze`. New check `every_side`.
  `lab.py --mp4`; `critters.py --check`; the review scripts take `--help`.
- Checks: critters, pops none on the six critter clips, mascot test 62 of 62, module self-tests, tests/ 34 of 34. The
  presets' own clips (zoo, crew, bodies, garden) were not re-recorded.
- Stands: stills, strips and pop checks only, never watched at speed. Next: the owner's verdict; a script layer for stories; more
  hand-drawn animals on `turn.py`.

## 2026-12-21 19:00 BRT · Claude Code cloud thread, Opus 5.6 · Core: bugs in timing, sound, render, checks, widgets
- Owner asked for a bug-fix pass over the whole kit in four parallel threads; this one owned the shared engine, the
  checks, the tools, the tests and the docs. Decisions are in docs/decisions.md (21 Dec 2026).
- Every film now fades in 0.5 s and out 1.5 s unless it sets `FADES`. Files are converted and tagged BT.709 (greens
  were visibly off). The mix gets one gain and a limiter, not a moving level. The beat finder no longer runs 24 to 28 ms early.
- `--check` runs every check on every core and names a missing letter where it shows. `--help` works on every tool.
- Drawing: speedometer arc and red zone, padlock shackle, key, mug handle, ticket, checkout, map trail, neon mountains
  that jumped back on wrapping, card outlines that changed while moving.
- New: `tests/` (63 tests, 15 s: `python -m unittest discover tests`), `motionkit/sheets.py` and `--parts` (short, wide
  review pictures), a craft check RANDOM for random numbers drawn after a skip (issue #21; the styles thread fixed the
  effects and scenes).
- Checked: `--check` on every example film gives 0 findings (one needed a shorter fade: vfx-reel), and the self-checks
  of framing, props, vehicles, transitions, widgets and robots. Stills only: nothing was watched or listened to.
- Stands: files rendered before today keep the old colours until rendered again. The two approved beat maps (One User,
  Kerfuffle) were left as they are. #40 (pops in approved films) and #33 wait on the owner; #21 can be closed.
- Next: hands are no longer traced while a film is only measured (day-reel's `--check`: over 15 min before, 5.5 min now);
  drawing their pixels still costs 3 to 5 s a frame in a hug or round a mug (told the people thread).

## 2026-12-21 18:56 BRT · Claude Code on the owner's Mac, Opus 5.6 · One command for every check, and set-up steps that work
- New `tools/check_all.py`: every check of the kit in one command (`--quick` for the ones that take seconds, `--only`,
  `--list`). It names what is missing on the computer first, and skips `lips` when `espeak-ng` is not installed.
- README Quick start and step 0 of the make-video skill: the clone and a `.venv`. The old
  `pip install -r requirements.txt` fails on a Mac with Homebrew's Python, and `python` may not exist outside the `.venv`.
- `motionkit.catalog --no-films` leaves out `films/`; two descriptions added in `tools/rive_anatomy.py`. No drawing code
  changed. The four mascot research commits made on the owner's Mac on 19 December are pushed with this.
- Stands: the whole set took 16 minutes on a busy Mac, half of it `robots` and `together`; `--quick` took under a minute.
  A new module with its own checks needs a line in `CHECKS` in `tools/check_all.py`.
- Next: nothing from this pass.

## 2026-12-21 00:15 BRT · Claude Code cloud helper, Opus 5.5 · Housekeeping: unused imports
- Removed six unused imports in the engine (b4f7104): `data`, `kinetic`, `lips`, `lyrics`, `presets`, `preview`.
  No film, example, scene, style or check changed; every motionkit module imports and the presets audit passes.
- Not touched: the unused imports and locals in `examples/` and `scenes/` (approved or creative files), and
  #40, #33, #21, which wait on the owner (#33 and #21 each note a tested local patch).
- Next: nothing from this pass.

## 2026-12-19 20:20 BRT · Claude Code cloud thread, Fable 5.2 · Mascot round 19: the owl from its side, rooted stalks, the bee's layers
- Owner (with a screenshot of the owl in profile): boxy, beak not standing out, feet not attached; the snail's eye
  stalks not connected at the bottom; the bee's layers. Rules in docs/RULES.md (twentieth remark), notes in
  docs/MASCOT-RIG.md (round 19).
- `critters.py`: owl outlines as cages, side keys for body, head, beak and toes (`_sides`, `face`), feet under the
  body, feathers on the back; snail stalks rooted 35 units in and merged with the head, each in a merge of its own;
  bee thorax painted over the abdomen, solid far legs, the hand after the head. New check `drawn_right` (in
  `critters.check`). Check passes, pops none on the six clips.
- Stands: stills and strips only, never watched at speed. Next: the owner's verdict; the owl's face in profile;
  front and back drawings of the bee and the snail; a script layer for stories.

## 2026-12-19 19:10 BRT · Claude Code cloud thread, Fable 5.2 · Mascot round 18: animated the way Rive's files are
- Owner: everything still too terrible, Rive not studied well enough. Played Rive's public character files in
  Rive's runtime and read 11 animations key by key (table in docs/MASCOT-RIG.md, round 18; rules in docs/RULES.md,
  nineteenth remark).
- New `motionkit/timeline.py` (keyed clips, a curve per key, stagger, layers, crossfades, blink, glances, measure).
  `critters.py` moved onto it: idle, weight, looks, blinks, acting, dance, hop, flight, crawl, three mouth shapes;
  owl tufts and tail turn with it. Lab clip critters_alive is new. Check passes, pops none on the six clips.
- Stands: stills, strips and the measure only, never watched at speed. Next: the owner's verdict; front and back
  drawings of the bee and the snail; the owl's back and profile; a script layer for stories.

## 2026-12-19 19:10 BRT · Claude Code on the owner's Mac, Opus 5.5 · Rive files, round two
- Owner: "you're not studying Rive well enough". Listed Rive's public repos (1,184 .riv files), drew 24 characters at
  exact frames with the official runtime, read them with `tools/rive_anatomy.py` (fixed: data binds are not artboard
  objects; unnamed parts are named by their parent). Findings in docs/MASCOT-RESEARCH.md ("round two"): a cat's
  180-degree head turn keyed pose by pose with the face clipped by the head, a muzzle turned by reshaping the outline,
  constraint clamps for necks, and a defect list of our owl, bee and snail by angle. No code in motionkit/ or
  examples/ changed (the cloud thread owns them). Nothing pushed.

## 2026-12-19 18:40 BRT · Claude Code cloud thread, Fable 5.2 · Mascot round 17: every direction
- Owner: bee head turned into her body, owl did not turn its body to walk, snail eye stalks merged. Rules in
  docs/RULES.md (eighteenth remark), notes in docs/MASCOT-RIG.md (round 17).
- `critters.py`: `NECK`, `face`, `around`, stalks out of the skin; lab clip critters_turn. Check passes, pops none.
- Stands: stills and strips only. The bee and the snail turn by mirroring; front and back drawings of them are
  the next step if the owner wants a real turn. The owl's back is plain.

## 2026-12-19 15:45 BRT · Claude Code cloud thread, Fable 5.2 · Mascot round 16: owl and snail turns, travel
- Owner: keep improving everything. Rules in docs/RULES.md (seventeenth remark), notes in docs/MASCOT-RIG.md (round 16).
- `critters.py`: owl discs on the ball head (72 degrees), snail face turn, `travel`, chest scallops; lab clip
  critters_go. One-piece check passes, pops none on critters, critters_sing, critters_go, critters_talk.
- Stands: stills and strips only. Next: the owner's verdict; a back view; a story script layer.

## 2026-12-19 15:20 BRT · Claude Code cloud thread, Fable 5.2 · Mascot round 15: one piece, bee head turn
- Owner: bee never turned its head and its mouth drifted from its eyes, owl feet and snail stalks came off; wants
  better shapes and abdomens. Rules in docs/RULES.md (sixteenth remark), notes in docs/MASCOT-RIG.md (round 15).
- `critters.py`: `sphere`, `pieces`, `check`, owl legs, snail house behind, new bee abdomen. Check passes, pops none.
- Stands: stills and strips only. Next: the owner's verdict; travel; the owl and snail on a fuller turn.

## 2026-12-19 14:50 BRT · Claude Code cloud thread, Fable 5.2 · Mascot round 14: owl, bee, snail turn, dance, sing
- Owner: the three are a good start with many problems; wants head turns, dance, singing. Rules in docs/RULES.md
  (fifteenth remark), notes in docs/MASCOT-RIG.md (round 14).
- `critters.py`: drawing faults fixed, `turned`, `look`, `dance`. Lab clip critters_sing; pops none on the three clips.
- Stands: stills and strips only, never seen in motion. Next: travel for each, a wider turn, the owner's verdict.

## 2026-12-19 14:30 BRT · Claude Code cloud thread, Fable 5.2 · Mascot round 13: owl, bee, snail as their own drawings
- Owner: the preset animals all have the same human face; rethink from scratch. Rules in docs/RULES.md (fourteenth
  remark), notes in docs/MASCOT-RIG.md (round 13).
- `examples/mascot-lab/critters.py`: three hand-drawn mascots with species anatomy, own poses, `Critter`, `talk`.
  Lab clips critters, critters_talk (pops none). Colours in the lab's brand.json.
- Stands: one view each, no turn, no travel, not in the standard test. Stills and strips only, never seen in motion.
- Next: the owner's verdict on these three before any other species; then a turn and a move cycle for each.

## 2026-12-19 14:10 BRT · Claude Code cloud thread, Fable 5.2 · Mascot round 12: body plans
- Owner: every animal was the same upright build; wants a real slug, bee, owl with wings. Rules in docs/RULES.md
  (thirteenth remark); notes and what Rive's sample files do in docs/MASCOT-RIG.md (round 12).
- `presets`: `rear` (slug, segments, snake, abdomen, haunch), `rear_len`, `yaw`, `arms='wings'`, feet talon and
  dangle, tail feathers. `drawn`: `scale='trail'`, `act` returns a copy. `mascot_test`: a floor rule for flyers.
  `zoo.py`: 43 mascots. Lab clips bodies, bodies2, bodies_act.
- Stands: all 62 mascots pass the standard test, pops none on the three clips. Looked at as stills and strips
  only, never in motion.
- Next: a real quadruped (leg chains with IK, head carried forward), wings and a house in front of a long body
  from behind, a slithering snake, the story layer. The owner's verdict on this round is open.

## 2026-12-19 13:50 BRT · Claude Code on the owner's Mac, Opus 5.5 · Rive files taken apart
- Owner: "find Rive files on the internet to explore and learn" (a real owl with wings, like Duolingo). Played 14 of
  Rive's public sample files in its web runtime and read them with a new `tools/rive_anatomy.py`. Findings in
  docs/MASCOT-RESEARCH.md ("Rive files taken apart"): a 360-degree head turn key by key, a four-legged body.
  No Rive file is in the repo. No code in motionkit/ changed (the cloud thread owns it).
- Next: copy the head-turn recipe and the body plans (bone chains per limb, two-stage IK) into drawn.py.

## 2026-12-19 12:50 BRT · Claude Code cloud thread, Fable 5.2 · Mascot round 11: far arm, tusks, muzzle kinds, garden animals
- Owner: the far arm and its shade showed on the lens side in a turn, tusks vanished, muzzles had the wrong shape
  for the animal, more small animals wanted. Rules in docs/RULES.md (twelfth remark); notes and what Rive, Live2D
  and Spine do in a turn in docs/MASCOT-RIG.md (round 11).
- `drawn`: `_near`, `_cover` (a part goes behind an edge as a wipe, never see-through), ghost limbs. `presets`: six
  muzzle kinds + `snout`, tusk parts, wings, a house, a coil, feelers, wing cases, rings, no arms, no feet.
  `zoo.py`: 36 animals. `mascot_test`: checks for the far arm and the tusks.
- Stands: all 55 mascots pass the standard test; pops none on garden, garden2, arms, snouts, zoo_turn. Looked at as
  stills and contact strips only, never in motion.
- Added after: `add(near=True)`, wings and a house in front of the body from behind (zoo 36 of 36 pass).
- Added after: a profile drawing per muzzle kind (`side=`), all 55 pass.
- Next: a slithering snake, the story layer. The owner's verdict on this round is open.

## 2026-12-19 12:40 BRT · Claude Code on the owner's Mac, Opus 5.5 · Research: how Rive, Spine and others turn mascots
- Owner: "a very deep research on Rive, Spine 2D, and maybe some other strategies". Four web research passes (Rive
  docs and runtime source, Spine guide and runtime source, Live2D/Moho/Harmony/Character Animator/games, papers and
  GitHub). Findings and a ranked fix list per bug in docs/MASCOT-RESEARCH.md. No code changed (the cloud thread owns
  motionkit/ and examples/mascot-lab/).
- Next: apply the ranked list in drawn.py: limb depth anchors with two stepped slots, shadows in the limb's group,
  feature depth weights plus stepped view swaps for muzzles, tusks with a Z offset.

## 2026-12-19 09:50 BRT · Claude Code cloud thread, Fable 5.2 · Mascot round 10c: mouths deformed on the snout
- Owner: "still some bugs in the mouth shape when they turn. Maybe we need to deform the shape". Rules in
  docs/RULES.md (eleventh remark).
- `drawn`: the snout as a parabola seen from above, mouth points mapped onto it, face shapes clipped to the snout or
  the skin, trunk attached at the face. `presets`: lips as a low form for faces without a snout. Test: two more
  mouth checks.
- Stands: all 45 pass; pops none; close-ups and twelve facings looked at. A snout still crossfades for about seven
  degrees just past the profile.

## 2026-12-19 09:15 BRT · Claude Code cloud thread, Fable 5.2 · Mascot round 10b: a snout is a form
- Owner: "as they turn, the mouth keeps facing the camera and it vanishes too late". Rules in docs/RULES.md (tenth remark).
- `drawn`: attach `scale='round'` (snout as a round form; `sub` outline, front, tip), shape names kept on the items.
  `presets`: muzzle, trunk, nose part `nosep`, cap brim on it. `mascot_test`: the mouth turns with the head.
- Stands: all 45 pass the standard test; pops none; every mascot looked at in twelve facings; small MP4 previews
  made for the owner's phone (not in git). People's profile is still flat.

## 2026-12-19 08:30 BRT · Claude Code cloud thread, Fable 5.2 · Mascot round 10: a zoo and a standard test
- Owner: "add all the animals in a zoo as mascots... all positions, all situations, all animations with accessories...
  Create a standard test for every single mascot, and if you find any bugs, fix the bug in the underlying
  framework". Rules in docs/RULES.md (ninth remark).
- New `motionkit/mascot_test.py` (the standard test) and `examples/mascot-lab/zoo.py` (26 animals). Presets: neck,
  trunk and tusks, horn, antlers, horns, masks, shell, thick tail. Faults the test found, fixed in `drawn`: the pose
  easing jump, yaw lost in `blend`, skin parts that vanished at a threshold, tails and hanging arms whose join filled
  a whole gap in one frame, muzzles, trunks and brims that faded in the air (now they go behind the form).
- Stands: all 45 mascots pass the standard test; drawn, character, presets checks pass; pops none on the zoo and
  crew clips; sheets looked at; not watched in motion.
- Weak: small gaps show between a hanging arm and the body; the ostrich's wings and the flamingo's body from the
  side; people's profile is still flat.
- Next: the owner's verdict; a story layer (who speaks, who listens, how they feel); a walk that covers ground.

## 2026-12-19 03:00 BRT · Claude Code cloud thread, Fable 5.2 · Mascot round 9: every side, expressions, 19 mascots
- Owner: "Cars have eyes on the side? ... all sides, expressions, more details more refinement ... more mascots
  more animals more humans". Rules in docs/RULES.md (eighth remark).
- `drawn.Art`: `surface`, `box`, `on` and the pose's `yaw` (every side from one drawing). `presets`: every part
  placed on the surfaces, vehicles as boxes with the eyes in the windscreen, hair long/curly/bun, big ears, a beak.
  `character`: `EXPRESSIONS`, `express`, a `frown` key, a blink per eye. Crew of 19; clips crew_turn, crew_faces.
- Stands: drawn, character, presets checks pass; every crew member passes the audit; pops none; stills looked
  at; not watched in motion.
- Next: the owner's verdict; a real profile for people (nose, chin); a walk that covers ground in profile.

## 2026-12-19 01:30 BRT · Claude Code cloud thread, Fable 5.2 · Mascot round 8: any mascot from a spec
- Owner: "a framework where I can ask for a mascot and an AI would be able to create any kind of animal or cute
  kid or person... including vehicles... tons of presets on body parts". Rules in docs/RULES.md (seventh remark).
- New `motionkit/character.py` (the contract, shared acting, lip sync, travel, audit) and `motionkit/presets.py`
  (part presets, `build`, `vehicle`). `examples/mascot-lab/crew.py`: six mascots and three vehicles from specs.
  Clips `crew_act`, `crew_talk`, `crew_go`. Skill `.claude/skills/make-mascot/SKILL.md`.
- Stands: drawn, character, presets checks pass (51 builds audited); pops none on the crew clips; stills looked
  at; not watched in motion, sound not heard.
- Next: the owner's verdict; a side view and a profile walk; port Capi onto `character`; a story script layer.

## 2026-12-19 00:40 BRT · Claude Code cloud thread, Fable 5.2 · Mascot round 7: one organic body
- Owner on Capi: "a little bit better. The parts of his body look a little bit disconnected... one organic thing
  with clothes, glasses, accessories." Rules in docs/RULES.md (one skin, bend not hinge, clothes cut by the body).
- `drawn.py`: `skin` (one merged outline), `bend` (a curved spine), several clips, tags and `wear`. Capi: one fur
  outline, a body that bends, a vest and glasses. New clip `capi_wear`.
- Next: the owner's verdict; soft (feathered) shade; a walk; a second view.

## 2026-12-18 23:55 BRT · Claude Code cloud thread, Fable 5.2 · Mascot round 6: a drawn mascot (Capi)
- Owner: "The Rive mascots have hundreds of parts. We need to achieve the same level of quality." Rules in
  docs/RULES.md (a mascot is a drawing first; the rig is small; nothing jumps or is too quick to read).
- New `motionkit/drawn.py` (pen, Art, keys, clips, limbs, act) and `examples/mascot-lab/capi.py` (151 shapes, 23
  parts). Four new clips in lab.py. The pop check now draws the half frame (pop or only quick) and has FAST_AREA.
- Stands: drawn, rig, puppet checks pass; pops none on the capi clips; stills looked at; not watched in motion.
- Next: the owner's verdict on Capi; a walk; a second view; drawn arms; more drawn mascots.

## 2026-12-18 22:45 BRT · Claude Code on the owner's Mac, Opus 5.5 · Duolingo web characters taken apart
- Pulled main to d3741e0. Loaded duolingo.com in a browser on the Mac: its home page characters are Lottie JSON
  drawn as SVG, with SVG posters. Counted layers, parenting, paths, shape keys; looked at close crops; compared
  with our mascot-lab cast. Findings in docs/MASCOT-RIG.md ("Duolingo's web characters taken apart"). No files kept.
- Installed requirements.txt into .venv (shapely was missing) to render the cast.
- Next: same as below (designed outlines, pushed poses, bigger faces, shape keys).

## 2026-12-18 22:40 BRT · Claude Code cloud thread, Fable 5.2 · Real Rive mascots taken apart
- Owner: "still too simple... download the Duolingo mascot and some others. How are they doing it? Are they SVGs?"
- Read rive-app's sample `.riv` files object by object; numbers and conclusions in docs/MASCOT-RIG.md ("What real
  Rive mascots are made of"). Duolingo's own files could not be reached from the cloud box and are not public.
- Next: art first. A mascot as real drawn vector paths (SVG, one or two views) and a binder onto the rig's bones.

## 2026-12-18 18:10 BRT · Claude Code cloud thread, Fable 5.2 · Mascot round 5: merged designed shapes, fixed paint order, pop check
- Owner on round 4: "still terrible... just ellipses... things changing a layer position, very abrupt, very violent,
  sometimes flickering... merging shapes, shape shifting". Rules in docs/RULES.md (three rules and a check).
- `puppet.draw` rewritten: fixed paint order with depth dissolves (no sorting), same-colour forms merged into one
  outline (`merge`, needs shapely: added to requirements.txt), `head_shape` (front and side outlines that morph),
  `plate` (ears, spikes, chest tuft), `Blob.patch` (a face as a region of the head). `rig` fills take an offset.
- `examples/mascot-lab/lab.py --pops`: fails on any frame where a solid blob changes at once. All clips pass.
- Stands: rig, lips, puppet checks pass; pops none; sheets and strips looked at; page plays headless. Not watched at
  speed or with sound. The designs are still the weak part (see docs/MASCOT-RIG.md, Round 5).
- Next: the owner's verdict; designed bodies, hands and feet (outlines, not balls); a tuner page.

## 2026-12-18 16:45 BRT · Claude Code cloud thread, Fable 5.2 · Mascot round 4: puppets posed in 3D, every angle, cycles
- Owner on the four flat mascots: arms "just hanging in different colors in front of their bodies"; wants more
  complex mascots and to fine tune "all the angles, positions, animations, cycles". Rules in docs/RULES.md.
- New `motionkit/puppet.py`: a mascot as balls and tubes in space drawn flat (design dict, `turn` for any angle,
  3D IK hands and feet, face on the head's surface, depth-sorted parts, contact shades, trailing tail/ears/hair,
  `walk`, `run`, `idle`, `wave`); `python -m motionkit.puppet`. `rig.hull`/`rig.Hull`; the recorder stores each
  path once and hulls as circles; the player loops and has pointer-follow grids.
- `examples/mascot-lab`: `cast.py` is now four puppets (Miso fox, Bibo penguin, Tuck dinosaur, Lia child) with
  angles/feelings/poses sheets; `lab.py` has 11 new clips (turntable, follow, walk-turn-wave, cycles, poses,
  feelings, rig, sing, compare, pt). The old blob mascots are gone. Findings: docs/MASCOT-RIG.md, Round 4.
- Stands: rig, lips and puppet checks pass; sheets and strips looked at; the page loads and plays headless with no
  errors; nobody has watched it at speed or with sound. The owner's verdict is open.
- Next: his remarks on the four; then a pose/design tuner with sliders, fingers and clothes shapes, a kids-song test.

## 2026-12-18 15:55 BRT · Claude Code cloud thread, Fable 5.2 · Mascot round 3: four flat mascots, guides switch
- Owner on Pom: "still terrible... maybe we need a way to disable those guidance affordances". `cast.py` is now
  `Mascot(design, ...)` over `DESIGNS` (Pom bear cub, Pip chick with a beak, Mochi bunny with spring ears, Fig frog):
  flat bodies, one shade band, low close eyes, stub arms. `rig` canvases gained `guides(fn)`; the web player hides
  captions and the rig overlay unless "Guides" is ticked. New clip "The cast". Rule lines in docs/RULES.md.
- Stands: rig and lips checks pass; stills reviewed, page plays headless; not watched with sound. Verdict open.
- Next: the owner picks a direction (or gives a reference mascot); then key poses for the turn, and a kids-song test.

## 2026-12-18 15:35 BRT · Claude Code cloud thread, Opus 5.5 · Mascot round 2: soft and borderless, learnt from Rive
- Owner on the first mascot: "terrible and full of hard borders, that's not how Rive mascots work; take inspiration
  from Duolingo-style light, cute mascots and from Rive's code". Rule added in docs/RULES.md (Characters).
- Studied rive-runtime (skinning, elastic ease, blend states, joysticks) and played its sample characters with
  @rive-app/canvas in headless Chromium (strips only; third-party files not copied). Findings in docs/MASCOT-RIG.md.
- `rig`: `elastic_out` (Rive's ElasticEase), `'elastic'`/`'bouncy'` keys, `gradient()` on both canvases and the
  web player. Lab: Pom replaces Sprout (borderless, flat or soft gradients, jiggling body, trailing nub arms, lagged
  turn, springy tuft and ears, smiling lower lids); new "follow with the eyes" clip. Preview page updated.
- Next: the owner's verdict on Pom; hand-drawn key poses for turn and look blended by an input (Rive joysticks).

## 2026-12-18 15:20 BRT · Claude Code cloud thread, Opus 5.5 · Rive/Spine-style mascot rig and phoneme lip sync
- An exploration the owner asked for: get closer to Rive/Spine mascot animation (bones, mesh deformation, physics,
  state machines) and sync mouths to spoken and sung voices. Findings and next steps: `docs/MASCOT-RIG.md`.
- New `motionkit/rig.py` (skeleton, skinned Bezier outlines with auto weights, warp lattice, two-bone IK, spring
  physics and a damped follower exact under random access, keys, mix, a state machine with cross-fades, a canvas
  that draws with cairo or records vector frames, `player_page()` a live page with sound). `python -m motionkit.rig`.
- New `motionkit/lips.py`: Rhubarb's nine mouth shapes from espeak-ng phonemes (en, pt-br, ...), from Rhubarb Lip
  Sync on the audio, or from letters; loudness on the jaw; a damped spring per mouth parameter; closures that read.
  `python -m motionkit.lips`. Both optional tools, both free; letters when missing.
- New `examples/mascot-lab` (Sprout, an original mascot; nine clips: rig x-ray, idle, hop, jump, IK reach, feelings,
  sung English on the beats, three lip-sync methods, a pt-BR line whose audio is passed in and not committed).
  README rows, make-video skill and AUDIO.md point to it.
- Stands: self-tests pass; clips reviewed as stills; the page loads and plays in headless Chromium. Not watched at
  speed with sound. A preview page was shared with the owner (not in git). No film, no render.
- Next: the owner's verdict on the preview; a kids-song test with a vocal stem; move Sprout's face, mouth and limbs
  into the kit so a new mascot is an outline and colours; maybe a small JS runtime for interactive pages.

## 2026-12-17 23:15 BRT · Claude Code cloud sub-agent, Opus 5.5 · Beats from the drum stem ([#22](https://github.com/programad/motion-kit/issues/22))
- `python -m motionkit.beats song.mp3 timing --stem drums.wav`: tempo and bar lines from the mix, beats tracked on
  the stem's onsets; prints both fit lines and how far the bars sit from the stem beats (warns over 0.05 s or on a
  length mismatch); beats.json carries `"onsets"`. New `python -m motionkit.beats --check` on synthetic audio.
  Docs: AUDIO.md, RULES.md, README, make-video skill. The mix-only output is unchanged (goat-on-my-car, same map).
- Open on #22: the review "strip on three hits" needs a real song with a drum stem and a film; none in the repo.
  Seen, not changed: beats come out about 0.03 s early, and a beat before the first two periods is dropped.

## 2026-12-17 22:30 UTC · Claude Code cloud thread, Opus 5.5 (lead plus seven sub-agents) · Kit round 4, stopped by the owner
- No film for the owner: the fourth pass on the kit, each area checkpointed to main as it went ("round 4, partial");
  the lead merged the round's README, RULES and scene-list text from the agents' reports. Stopped here at the owner's
  request; nothing is left uncommitted.
- Craft checks (new `motionkit/craft.py`, run by `render --check`): the last words hold 1.5 s (END), no words ride a
  seam (LABEL SEAM), a film over 20 s has a designed seam (SEAM FLOOR); each with a self-test. Seams added to 12
  examples, end holds to 6. On request only, not landed: storyboard.csv for every film, grey stand-ins at cast size.
- Light: the sun and moon are far lights (parallel shadows), the rim lights only the outer edge, the form shade fills
  its lit prints, `dark()` leaves one pool per lamp, `window(opening=)`, `covered()` reads a cutout; five new checks.
  The light reel is remade as one day of one person (41 s).
- Liquid: `Fill.splash`, `Fill.rings`, `drip(into=)` (a splash stays in its vessel, checked), a Pour level fix, the
  `tube` vessel, tinted glass, a lamp in a puddle. The liquid reel is remade around a cat that watches liquid (40 s).
- Together: `walk_off` (a facing move that turns by stepping into a walk, no cut) with seam checks. The together reel
  is now Nana's birthday as one day out (40 s).
- Polish: robot knees on the hip-to-foot line seen from the front, held things drawn from behind, dark hair stays dark
  in dark looks, laundromat `pair()` and `seat_end`, a child on the stairwell.
- New `examples/day-reel`: "a windy day", 50 s in claymation, a scarf as the running object.
- Stands: `render --check` 0 findings on the day, together, liquid, light, robots, cloth and framing reels at the end;
  the module checks pass. Self-reviews only for light (23/30), liquid (22/30), together (about 23/30) and day (23/30):
  no outside reviewer has scored them. An outside review scored robots-reel 16, cloth-reel 15 and framing-reel 19
  (bar 22): two characters overlap and a parcel changes at a cut (robots), the runner freezes mid-stride after a stop
  (cloth), the payoff is lost in a wide (framing). Previews exist only in the session's `out/` (nothing uploaded).
- Kit gaps found: robots front and back walks put both feet on one track; `cloth.walker` keeps the run's foot keys
  after a stop; hair takes no wind; `cloth.Cape` nearly invisible at yaw 30; `cloth.Scarf` tails dark and at the
  armpit; `cloth.Kite` tail hangs straight in strong wind; `cloth.Pendant` light passes through the table; three
  parcel drawings for one thing; `styled.materials` crashes on tiny slivers; two people in one `look.character` pass
  get grey skin; `figure.lie` vanishes in the trace; `transitions.push` at 50 % is a muddy double exposure.
- Next: an outside review of the remade light, liquid, together and day reels; fix the robots, cloth and framing
  reels from their review; the kit gaps above; the site entries (`site/demos.json`) for round 4's reels.

## 2026-12-17 10:37 BRT · OpenAI Dot · River Post style kit
- Extended [#8](https://github.com/programad/motion-kit/issues/8), [#10](https://github.com/programad/motion-kit/issues/10), [#12](https://github.com/programad/motion-kit/issues/12), [#13](https://github.com/programad/motion-kit/issues/13) and [#17](https://github.com/programad/motion-kit/issues/17) in [the River Post demo](examples/river-post/README.md). Four style recipes and one opt-in camera finish; the tested film is still awaiting creative review.
- See the demo for local validation commands and five shot strips. No video release, Pages dispatch, new runner or CI trigger. The requested persistent agent launcher was unavailable; Dot built and self-reviewed the kit locally.

## 2026-12-16 (later) · Claude Code cloud thread, Opus 5.5 (lead plus nine sub-agents) · Kit round 3: looks with their people, floor and gaze, cloth, framing, three reels, six places
- No film: the third pass on the kit, each area checkpointed to main as it went (44 commits "round 3, partial"); the
  lead merged README, RULES, the scene list, `site/demos.json` and regenerated `docs/img/scenes.jpg`.
- Styles: every sample sheet draws its people through `look.character`; photocopy, gouache, wash, soft-3d and
  art-deco people fixed; comic-panel and synthwave-80s built (`comic` and `synth` manners, `fx.grid_floor`,
  `offset_print`); two new looks, charcoal-sketch and claymation. 76 styles, no recipe left open.
- Figure: `look_at=` (head first, eyes for the rest), nods and shakes that turn the whole head, a shrug that lifts the
  shoulders, cross-legged on the floor, lying on the back or side (`figure.lie`), `sit_floor`, `lie_back`, `get_up`,
  a short kneel; the old pop-ana hip failure fixed in the build, so `python -m motionkit.figure` exits 0.
- Together: `help_up`, `carry`, `pass_across`, `dance_turn`, `walk_up` with a thing in hand, a high five planned off
  the faces for any camera; the together reel is now 40 s with the new moves. 22 interactions, 0 failures.
- Robots: `hold2` (two hands), `elbow='down'`, a back view and `route(horizon=)` in perspective, a visor that wraps so a
  head shake reads; new `examples/robots-reel` (34 s).
- New `motionkit/cloth.py` (seeded wind, ropes, flags, bunting, windsock, cape and scarf on a person, sign on chains,
  pendant lamp, kite, washing line; six checks) and `examples/cloth-reel` (27.5 s).
- New `motionkit/framing.py` (shot sizes from the people's own anchors in 16:9 and 9:16, 13 composition and cut rules
  as numbers, `framing.expect` for a film's `--check`) and `examples/framing-reel` (29 s, two people talking).
- Animals: rabbit, squirrel, elephant, turtle, hen, penguin, owl, frog; the back of the head; `leap` onto a lap or a
  sofa, `rub`, `walk_dog`; eyes that survive any look.
- Places: stairwell (people climb its real treads), hallway, home-kitchen, supermarket, laundromat, library; a seated
  stand-in for scene sheets. 50 ready, 0 problems.
- An outside review (docs/REVIEW.md) of three reels, by an agent that did not write them: light-reel 12/30,
  liquid-reel 18/30, together-reel 18/30 (bar 22). Its findings are in the thread's round 4 brief: no thread
  through the shots, endings too short, labels riding through seams, rings outside a glass, a faceless high five,
  grey bystanders at the cast's size. Every kit check on those reels passes, so the review found what the checks miss.
- Stands: every module command and check passes (figure, together, robots, animals, cloth, framing, styled, styles,
  scenes, vehicles, props, widgets, catalog); stills, strips and numbers only, nothing watched at speed. The new reels
  have previews but no web copy in the README (the owner watches first).
- Weak: turning while walking together is not built; lying is exact only side-on; front-view robot walks bend the
  knees sideways; laundromat end seats crowd broad builds; dark hair on a dark page lifts to grey in a few looks.
- Next: round 4, the review's fixes to the three reels and a review of the four new ones.

## 2026-12-16 · Claude Code cloud thread, Opus 5.5 (lead plus eight sub-agents) · Kit round 2: characters in every look, weight, liquids, vehicles from any angle, six places
- No film: the second open-ended pass on the kit. Each area by one sub-agent on its own files, checkpointed to main as
  it went (59 commits marked "round 2, partial"); the lead merged README, RULES, the scene list and `site/demos.json`.
- New `motionkit/styled.py` and `look.character(ctx, draw, at=)`: any person, animal, mascot, robot or prop drawn in
  the brand's manner (traced into flat colour areas, inked from the brand, redrawn by the manner's own block; faces
  stay readable, inks hold over a walk). `python -m motionkit.styled`: 69 styles, 0 problems.
- Figure: a whole flight of stairs up or down with a rail, moves with weight (pick up, squat lift, one-sided carry,
  push and pull, sit with hands on knees or arm rests, kneel), seven everyday poses and six everyday moves, `arm_to`,
  a side bend, `action_report`. Existing figure sheets are pixel-identical.
- Together: face cover and hands-that-meet checks, eased reach arcs, `toast`, `point_at`, `back_pat`,
  `stroll(start=, stop=)`, `walk_up(then=)`; `examples/together-reel` (30 s). 15 interactions, 0 failures.
- Robots: distinct heads with a silhouette check, servo moves and gestures, a groove that loops, jointed android hands,
  `route()` along waypoints, `GEAR` tools, `handover`/`point_show`/`high_five` with a person, three-quarter side planes.
- Props and widgets: about thirty new things, things that move with one number (doors, fridge, lamp, kettle, tap,
  drawers, curtains, a page), four older props fixed (desk panel, chair back, bin lid, sofa back); fourteen app-screen
  pieces with states; a stand check and a words-in-card check.
- Vehicles: one 3D body per vehicle, `car_angle`/`bus_angle`/`truck_angle` at any yaw, top views of everything,
  doors, `springs()`, traffic that queues at a light (`Lane`); junction-above runs on it. `--check`: 0 findings.
- New `motionkit/liquid.py` (fill from the vessel's shape, slosh, pour, drips, splash, rain, sea, fizz, steam, spill;
  seven checks) and `examples/liquid-reel` (32.5 s).
- Six new places, ready: waiting-room, bus-ride, classroom, dinner-for-two, park, beach. 44 ready, 0 problems.
- History: one old commit on main carried a personal name and email; with the owner's approval main was rewritten so
  it carries the no-reply identity (and three commits' -0300 zone shown as UTC, same instants) and force-pushed.
  Any other clone must `git fetch origin && git reset --hard origin/main` once. `tools/check_history.py` now accepts a
  coding tool's own no-reply identity (as AGENTS.md allows) and says clean.
- Stands: every check named above passes; stills, strips and numbers only, nothing watched at speed. The two new reels
  have previews but no web copy in the README yet (the owner watches first). The docs/REVIEW.md outside review of the
  two reels has not been run.
- Weak, said plainly: four planned two-person moves were not built (carry together, help up, dance turn, pass across
  a table); no cross-legged sitting or lying pose (the rig has no leg twist or body roll); the android's handover
  elbow rises like a wing; scene extras are plain shapes; `look.character` costs about 0.1 s a character a frame.
- Next: round 3 in the same thread.

## 2026-12-15 20:00 UTC · Claude Code cloud thread, Fable 5.2 (lead plus seven sub-agents) · Kit round 1: people who touch, light, six scenes, five looks, animals, mascots
- No film: an open-ended pass on the kit, each area by one sub-agent on its own files, reviewed and merged by the lead.
  New `motionkit/together.py` (two people of the figure rig who touch: handshake, high five, fist bump, hug, hand on
  a shoulder, hand a thing over, talk in turns, stroll; contacts planned in one world, paint order from depth, traced
  3D hands; `python -m motionkit.together out/together/together.png`: 9 interactions, 0 failures). New
  `motionkit/light.py` with `examples/light-reel` (one `Light` drives a shot: time of day, cast and long shadows, rim
  and shade, window light, god rays, lens flare, lamps; `python -m motionkit.light`: 0 findings). The six recipe
  scenes are built and ready (ai-mascot-room, inside-the-computer, launch-button, document, timeline,
  dashboard-wall): 38 ready, 0 problems in both formats. Five new built looks (linocut, torn-collage,
  isometric-blocks, airbrush-chrome, gouache-storybook) and a second pass on woodblock, cyanotype and letterpress.
  Animals: any angle (`yaw=`, `pitch=`, a turn-around), follow-through, `pet`, `feed`, `fetch`, `sniff`, `in_file`,
  `land_on`. Mascots: a front walk with weight, a clean sit, hands that go round the head, `groove`, `jump_arms`,
  `scoot_squash`, `turn_to`, `glance`. `python -m motionkit.styles --overview` now writes `docs/img/styles-built.jpg`.
- Fixed on the way: `examples/emotion-reel` did not load (the cast has 24 expressions, the reel listed 23). Words in
  a hand-drawn look wobbled differently in every process (`core.text` seeded the wobble with Python's `hash()`):
  the seed is `zlib.crc32` now, so two runs of a sheet are the same bytes (kit-tour and seven looks were not).
- Stands: every module command and check passes; the contact sheets of the older examples are pixel-identical to
  before. Stills, strips and numeric checks only: nothing was watched at speed. README, RULES, the scene and style lists and `site/demos.json` carry all of it.
- Weak, said plainly: in a side-on hug the taller one's arm crosses the shorter one's face; in a three-quarter talk
  a speaker's gesturing hand can come close to the listener's face; a traced hand costs about half a second a
  frame; an animal seen from behind has a plain back of the head; people are still flat in every look.
- Next (round 2, same thread): people who take on the look's line and texture, robots, liquid shapes, vehicles from
  more angles, stairs down, a toast and carrying a thing together.

## 2026-12-14 15:30 UTC · Claude Code cloud thread, Opus 5.5 · Containers, grips, loose hands, live player
- Owner's review of a film preview. Containers: `look.card`/`look.bubble` return `core.inside`; the check fails words
  nearer an edge than `ROOM_PAD` and overlaps inside a container. Mascot `reach_to` fails a hand short of its prop.
  `figure.arms_over` redraws forearms with hands over a held prop; `motionkit.sense` fails hands redrawn alone.
- live.py: the sound waits ("buffering") after a jump until 0.6 s of picture is ready; pre-draw starts at the
  playhead; frames kept in ~/.cache/motionkit-live by a key of kit+film files (KEEP=2). Owner: "way better".
- Next: owner's approval of the preview, then the master.

## 2026-12-14 16:20 UTC · Claude Code cloud thread, Opus 5.5 · Simpler suit front
- Owner: the collar rings and points were "so confusing". Removed them (and the knot shade): a suit is the shirt's V,
  the tie and the lapels; the V narrows side on (`V_SIDE`). Rule rewritten in docs/RULES.md.

## 2026-12-14 16:10 UTC · Claude Code cloud thread, Opus 5.5 · Collars round the neck
- Owner: "collars" still wrong. The suit's shirt collar and the jacket's collar are now rings round the neck in 3D,
  seen a little from above (`COLLAR_TILT`), the jacket's rolling down into the lapels (`JACKET_COLLAR`); the
  collar points fold from the neck to a point beside the knot. Sheet 8 in motion-kit/collars/.

## 2026-12-14 15:45 UTC · Claude Code cloud thread, Opus 5.5 · Tie under the coat; shirt collar round the neck
- Owner: the tie lay over the jacket's closed front in a front view; collars still misaligned in three-quarter
  views. The tie now tapers into the V and ends where the lapels meet (check `tie_outside`, caught 33 cases on the
  old drawing). A suit's shirt has a collar band round the neck in 3D (`draw_shirt_collar`), no skin notch.
- Checks: figure (only the known pop-ana hip check fails), workdesk --check passes. Sheets: motion-kit/collars/ 1-7.

## 2026-12-14 15:20 UTC · Claude Code cloud thread, Opus 5.5 · Shoulders side on
- Owner, 14 Dec: "not forgetting the shapes of shoulders". Side on, the sleeve's dome stood level with the neck's base
  and the neck's round end dipped between it and the torso (a front neckline on a side view). Now the hanging arm's
  top drops under the trapezius side on (`SIDE_CAP_DROP`), the shoulder rows are shallower (`SHOULDER_D`), the neck's
  base is nearly flat (`NECK_BASE`). Check `shoulder_problems` + self-test in `python -m motionkit.figure`.
- Review sheets split into short, wide images (owner: a tall image can't be zoomed): project folder motion-kit/collars/.

## 2026-12-14 11:55 (Brasília) · Codex, GPT-6 · Agent guidance
- Scoped production guidance to the stage at hand while keeping review and approval requirements. See [AGENTS.md](AGENTS.md). Local instructions only. No release or publishing action. Continue the prior project handoff below.

## 2026-12-14 14:45 UTC · Claude Code cloud thread, Opus 5.5 · Collars, lapels and ties turn with the body; party hat
- Owner, 14 Dec (Pós-Quântico preview): collars drawn as if facing the camera on turned bodies, lapels lying over the
  shoulder, the tie reading over the coat, a jacket misaligned round a T-shirt, party hats on foreheads.
- `figure.outfit_torso` now places front pieces with `front()`: by width (not angle), on a straight roll line from
  the throat to the button, hanging straight below it, flatter and a little inside the torso; the near lapel covers
  the V when turned. New hat kind `party` (`draw_party_hat`, seated with `crown_top`). Rules in docs/RULES.md.
- Check: `front_problems` + `front_selftest` in `python -m motionkit.figure` (0 failures; the only failure left is
  the known pop-ana hip check). Review sheet: before/after of the owner's frames with 4x crops, every front outfit.
- Not done: shoulder shapes were not redrawn beyond the lapels no longer lying on them; the hip check is untouched.
- Next: the Pós-Quântico film switches its party hats to `hat='party'` and refreshes the live preview.

## 2026-12-12 18:26 (Brasília) · Codex, GPT-6 · Cast continuity
- Closed the external experiment and stopped its previews. Kept the [cast review checklist](docs/RULES.md#keep-one-drawing-style-through-the-gag-owner-review-12-dec-2026) for matching live poses to approved artwork.

## 2026-12-11 17:50 (Brasília) · Codex, GPT-6 · Final render
- Rendered the approved film and phone copy. Reviewed each detected change around its frame and recorded the intentional cues in the film. Final forensics found zero remaining issues, with 0 ms offset at both ends. Checked picture and audio fades. The live preview remains open by request.

## 2026-12-11 17:40 (Brasília) · Codex, GPT-6 · Preview detail pass
- Matched the parasol ribs to the pole. Added two tapered curves only where the arms meet the torso. Verified the close-up and both wide shots. Sense and all 4,320 frames passed. The live preview stays open for review before export.

## 2026-12-11 17:35 (Brasília) · Codex, GPT-6 · Local film review
- Joined the swim shorts at the waist, added a drawstring and separated the inline microphone from the take number. Checked the waist and badge at multiple scales. All 4,320 frames passed.
- Opened the gaps under the canopy, kept the support ribs behind the actor and used the projected finger paths to draw a flat grip. Changed the skin palette to keep legs visible on sand. The updated film passed sense, pace and frame checks.
- Added the clothing, badge, silhouette and prop checks in docs/RULES.md. The local preview stays open for feedback before export.

## 2026-12-11 16:59 (Brasília) · Codex, GPT-6 · Character review
- Replaced spray with waves behind the actor. Redrew the boss’s hair and moved the straw clear of his head. Updated the motion and character rules. All 4,320 frames passed. Left the local player open for feedback.

## 2026-12-11 16:48 (Brasília) · Codex, GPT-6 · Local film preview
- Reviewed a 39-shot film in the live player. Two independent reviews scored 25/30. Storyboard, sense, pace and frame checks passed after revisions.
- Owner requested the preview stay open for changes. Await approval before export. No engine edits.
- Refitted the shirt, collar and tie. Redrew the curls and anchored head movement at the neck. Added the character review notes to docs/RULES.md. Revised cut passed all 4,320 frame checks.

Entry format:

```text
## 2026-12-14 12:35 UTC · Claude Code cloud thread, Opus 5.5 · Held hand as big as the mitten
- Owner: the CTO's mug hand was smaller than his keyboard hand. The 3D hand covered ~0.6 of the mitten's area; it
  and the held things are now `HAND_3D` = 1.3 times the build's hand (`workdesk.held_len`). Check:
  `hand_size_problems` (0.8-1.25 of the mitten, every build) with a self-test.

## 2026-12-14 11:45 UTC · Claude Code cloud thread, Opus 5.5 · White crescent at the cuff; a round wrist
- Owner: white shapes at the end of the sleeve. The sleeve's cover shape had a round end past the drawn cuff, so it
  cut a hole in the hand. Now cut flat at the cuff (`hands.Cone(flat_b=True)`), and the hand has a rounded wrist
  (`Hand.wrist_box`) joined into the palm. All checks pass; grips sheet redrawn.

## 2026-12-14 11:40 UTC · Claude Code cloud thread, Opus 5.5 · Held things cut by the body in front of them
- Owner, 14 Dec: hands and mugs drawn in front of the arm where they should be behind. A held thing and its hand
  were drawn over the whole forearm. Now `hands.cover` traces every pixel against the sleeve, arms, torso and head
  (`workdesk.body_shapes`) and masks the drawing where the body is in front.
- Check: `workdesk.cover_problems` (in `--check`, with a self-test that the old drawing is caught). All checks
  pass; desk reel 0 findings. Sheets: `--grips`, and every view x grip at the desk.
- Next: owner reviews the new sheet.

## 2026-12-14 00:45 UTC · Claude Code cloud thread, Opus 5.5 · One 3D hand for every grip
- Owner, 13 Dec: the mug grip was "terrible": the hand pointed up and diagonal while the fingers went round level.
  Cause: the mitten and the finger rings were posed separately. New `motionkit/hands.py`: one hand rig (palm,
  knuckle line, three-jointed fingers and an opposing thumb, in human ranges), grips solved from contact (mug by body,
  mug by handle, can, bottle, phone, pen), drawn in 3D (SDF, flat, no outline, ~0.6 s a hand at film size).
  `workdesk.hold` uses it; the old `_hold` rings, `finger_problems` and `WRIST_*` are gone.
- Checks: `hands.problems` (palm, knuckles, bend planes, joint ranges, penetration, contact, level, wrist) inside
  `grip_problems`; `--check` passes for every build x view x device x grip and proves five broken hands are caught.
  Things are smaller (real sizes x 1.1); round things grow with a wide hand (`size_hand`). Desk reel: 0 findings.
- Not done: no photo references (the network blocks image sites); the sheet relies on hand proportions. The pen is
  the weakest grip. Figures outside `workdesk` still use mittens.
- Next: owner reviews the grips sheet (`--grips`) before any film uses the new hand.

## 2026-12-11 22:50 UTC · Claude Code cloud thread, Opus 5.5 · Desk reel approved; lessons written down
- The owner approved the desk reel after seven review rounds. Lessons are in
  `docs/postmortems/2026-12-11-desk-reel-3d-order.md` and linked from `docs/CRAFT.md` (section 6) and the README's
  workdesk section. Each remark's rule is in `docs/RULES.md`, with its check in `workdesk.check`/`check_all`.
- Next: films with people at desks use `motionkit.workdesk`. The reel needs no master render (it is a test bench).

## 2026-12-11 22:10 UTC · Claude Code cloud thread, Opus 5.5 · Arm seam: straight sides only, folded arms
- Owner: the seam went round the whole arm. Now `figure.seamed` strokes only the two long sides of each arm part
  (outer tangents of its end circles, `_sides`), clipped to the torso or, for a forearm folded over its own upper
  arm of the same colour, to that upper arm, and masked to the part's own drawn shape.
- Looked at: the outfits and poses sheets, the desk reel's frames. All checks pass.
- Next: owner reviews the live preview.

## 2026-12-11 21:45 UTC · Claude Code cloud thread, Opus 5.5 · Desk review 6: monitor order, arm slivers, sleeve seam
- Owner: the monitor sank behind the desk in the orbit shot; a light spike by the wrist; asked for a thin seam where
  a same-coloured arm crosses the torso. Fixed: the monitor joins what is drawn after the desk top; typing arms rest
  against the sides (abd 0) and a far arm behind the body gets cloth between it and the body (`rig.arm_web`, set by
  workdesk only); `figure.seamed` draws the seam for every figure in every film.
- Checks: things on the desk drawn under the top; room between an arm and the body (`workdesk.arm_gaps`), each
  with a self-test on the shot's own frame. Looked at the outfits and poses sheets and the reel's frames.
- Next: owner reviews the live preview.

## 2026-12-11 21:10 UTC · Claude Code cloud thread, Opus 5.5 · Desk review 5: mug handle hand, chair base
- Owner: the fingers round the mug handle still looked bent outward (coffee shot); a chair spoke crossed a shoe
  (over the shoulder). The handle hand now bends at the wrist to lie across the handle and is closed (new 'handle'
  hand shape, `figure` arm key `wrist`, `workdesk.held_arm`); the chair base turns so one spoke points forward
  between the feet.
- Checks: hand along the handle's bar or with open fingers fails (`grip_problems`), tested on the coffee shot's own
  frame; a spoke under a shoe fails (`check`). Looked at 4x close-ups of the handle grip at 7 angles and the reel.
- Next: owner reviews the live preview.

## 2026-12-11 19:50 UTC · Claude Code cloud thread, Opus 5.5 · Desk review 4: hair behind sleeves, desk as one box
- Owner's fourth desk review. Hanging hair is its own layer while the face shows, under the torso and both upper
  arms (`figure.py` puts order 1.9 behind the upper arms; `workdesk` draws a 'hair' piece fixed under them).
- The desk is rebuilt as one box: legs at the four corners just inside the top's edge, the panel between the far
  legs nearly flush with their outer faces, legs and panel always drawn before the top.
- New checks and self-tests: a leg over the top, a leg off its corner, a panel set back, hair over a sleeve.
- Looked at: every view of the desk reel at full size, side, three-quarter, face-and-screen and low-side for the
  seven long-haired builds. `workdesk --check`, `figure` checks, `sense`, `render --check`, `catalog --missing` pass.
- Next: owner reviews the live preview.

## 2026-12-11 19:55 (Brasília) · Claude Code cloud thread, Opus 5.5 · Desk review 3: legs, chair, hair, far elbow
- Owner's third desk review (Iris over the shoulder and from the side). Fixed: the legs are two pieces (the whole
  legs under the seat, the thighs again over it: `figure.draw(only={1.05})`), the seat is deeper; the chair post
  is a centred upright from the seat's top into the backrest; the gas lift is cut in two (under the seat / its
  foot, which can hide feet); hanging hair is drawn over the head from three-quarter back on (`figure.py`); the
  torso cut runs along the axis the camera sees longer and any torso pair triggers it, so a far elbow no longer
  shows on the chest; typing hands use the new `'type'` shape (fingers curled onto the keys).
- New self-test: the back of a long-haired head from behind must be hair-coloured. Rules in docs/RULES.md.
- Looked at: sheets for pop-sam, pop-iris, cute, chunky at full size; backs of every hanging-hair build at 7 yaws;
  15 full frames across the desk reel. `workdesk --check`, `figure` checks, `sense`, `render --check`,
  `catalog --missing` pass.
- Next: owner reviews the live preview.

## 2026-12-11 19:20 (Brasília) · Claude Code cloud thread, Opus 5.5 · One 3D model for desk shots
- Owner's second review of the desk reel (feet over the chair over the shoulder, stand past the desk, fingers bent
  backward round a mug, the elbow and arm in front of the torso, a short laptop, a phone behind the hand from behind,
  an off-centre chair post). Fixed in `motionkit/workdesk.py` with a new `motionkit/occlude.py`: every piece has 3D
  volumes and the draw order comes from rays toward the lens (pieces that hide each other are cut in two); the chair
  is one object (seat, seat sides, centred post on a bar under the seat, backrest behind the body's drawn rear); the
  desk grows to hold the stand and clears the belly; typing arms hang at the side; the laptop has real ratios and
  never gets much wider than the shoulders; handle fingers cross the bar toward the mug; the phone's screen is drawn
  over the palm when the lens sees it.
- New checks in `check`/`grip_problems`: order against the model, mutual pairs left uncut, body through furniture,
  stand or laptop past the desk edge, laptop ratios, arms not hanging, backward fingers (`finger_problems`), phone
  screen turned from the eyes. `--check` self-tests each. Rules in docs/RULES.md (Physical sense).
- Looked at: sheets for pop-sam, cute, chunky and pop-iris; grips; every desk-reel shot's sense crops. `workdesk
  --check`, `sense`, `render --check` (0 findings) and `catalog --missing` pass.
- Not fixed, seen: from over the shoulder the near hand on the keys reads a little like a raised palm (foreshortened
  flat hand); a later pass could draw the back of a flat hand shorter from above.
- Next: owner reviews the live preview of examples/desk-reel.

## 2026-12-11 16:20 (Brasília) · Claude Code cloud thread, Opus 5.5 · Inward grips and chair layers
- Owner review of the desk reel: the mug was held outward, and the feet showed behind the chair. Fixed in
  `motionkit/workdesk.py`: the palm faces the body's midline, fingers round the far side, thumb on the near side; the
  chair's base is ordered against the feet and its back against the hips, depths measured level at the floor.
- New checks: `grip_problems` fails a thing on the outside of the hand; `check` fails furniture drawn on the wrong side
  of the body; `--check` self-tests that both are caught. Rules in docs/RULES.md (Physical sense).
- Looked at: `--sheet` and `--grips` for pop-sam, cute and pop-iris, the desk-reel sense crops and contact sheet.
  `workdesk --check`, `sense` and `render --check` pass (0 findings).
- Next: owner reviews the live preview of examples/desk-reel.

## 2026-12-11 15:10 (Brasília) · Claude Code cloud thread, Opus 5.5 · Postmortem: desk, monitor and mug
- Did: wrote `docs/postmortems/2026-12-11-desk-monitor-grip.md`: why one film's desk shots took seven owner
  review rounds (wrong staging in late-night-desk, no shared prop camera, contact and grip rules only in prose, an
  approved 3D button left in a film's cast, QA at a quarter size and on stills) and a backlog that would catch it
  (staging check, prop yaw from one camera, surfaces as data, a hold contract, promote-on-approval in catalog,
  close QA crops, a desk/laptop/mug starter sheet).
- State: on main. Nothing in the backlog is built yet.
- Next: a fine-tuning pass on figure, props and the desk scenes picks the backlog up from that doc.

## 2026-12-11 15:25 (Brasília) · Claude Code cloud thread, Opus 5.5 · People at desks, screens and held things in one camera
- Did: after seven review rounds on one desk scene (postmortem in `docs/postmortems/2026-12-11-desk-monitor-grip.md`,
  now with a "What was built" section): `figure.Rig.proj` takes a camera `pitch` (0 = unchanged); new
  `motionkit/workdesk.py` places desk, chair, monitor, laptop, keyboard, mug, phone, can and bottle around the seated
  body in its own frame and draws them with the person's yaw and pitch (8 named views, sizes from the body part that
  uses them, layer order from the geometry, screens as one affine map), `workdesk.hold` for grips that follow the
  thing's surface from outside its outline, staging and grip checks over 5 builds x 8 views x 2 devices x 5 grips
  with self-tests (`--check`), sheets `--sheet`/`--grips` (`docs/img/workdesk-*.jpg`). New `motionkit/sense.py`:
  full-size crops of every hand, held thing, screen and desk item (`C.focus`), the kit's findings, and a `sense.md`
  per film with six questions per shot that must be answered; required before every preview (make-video skill,
  RULES "Physical sense", README). `examples/desk-reel` is the test bench: check 0 findings, sense passes.
- State: on main. Only stills, strips and a half-size preview were looked at; nobody watched it at speed.
- Next: rebuild `late-night-desk` on workdesk when a film next uses it; pens, books, sofa-with-phone and car seats in
  the same one-camera way; a two-frame shimmer crop in sense for moving cameras.

## 2026-12-11 12:45 (Brasília) · Claude Code cloud thread, Opus 5.5 · Ideas from an agent-first 3D engine
- Did: read a public agent-first 3D engine (typed scenes, a validator whose errors carry a fix, motion assertions
  over a sampled trace) for ideas only; no code or assets taken. New `motionkit/expect.py`: a film's `EXPECT` list
  (`visible`, `gone`, `before`, `moves`, `still`, `in_frame`, `at`) is judged by `render --check` on the measured
  boxes; each failure says what happened and what to change, an unknown tag gets "did you mean".
  `python -m motionkit.expect film.py` lists every tag with when and where it is on screen. `Style.col` names the
  closest brand colours for an unknown name. The blank example carries an EXPECT list (passes; a deliberately wrong
  list fails all six with the right hints). README section, RULES (Process), make-video skill step 9.
- Skipped: 3D/WebGPU engine, JSON patches (live preview already reloads on save), platform export presets and loop
  seam checks (no vertical or looping films yet), photo-to-scene compare.
- State: on main. A remote branch `claude/fx-glitch-slices` from another session makes `tools/check_history.py`
  report one finding; left alone.
- Next: add EXPECT lists to the other examples when they are next touched.

## 2026-12-11 12:20 (Brasília) · Claude Code cloud thread, Opus 5.5 · Live web preview
- Did: the owner wants the preview as a web page that plays live (as the browser-drawn films of another project do), not an MP4. New `motionkit/live.py` (`python -m motionkit.live film.py`): a local server draws frames on demand in a process pool (half size, JPEG), the page uses the mixed soundtrack (with FADES) as its clock and shows the newest ready frame, so sync holds; pause draws the exact frame; saving any film file reloads it at the same moment; shots on the seek bar, loop, frame step, slow speeds. goat-on-my-car: ready in 11 s, plays 30 of 30 fps on 4 cores with 0 frames of lag, reload checked. `motionkit.preview` (MP4) stays only for someone away from the computer. Skill step 10, RULES, README, CLAUDE.md say live preview first, master after approval.
- State: on main.
- Next: nothing pending.

## 2026-12-11 11:55 (Brasília) · Claude Code cloud thread, Opus 5.5 · Preview first, render once
- Did: new `motionkit/preview.py` (`python -m motionkit.preview film.py [--serve 8765] [--from/--to] [--fps 15]`):
  half-size frames at the film's fps with a fast encoder, the same sound mix as the master (a stretch gets its own
  slice of it), the film's `FADES`, no checks or forensics, and `preview.html`, a player with every shot on the seek
  bar (frame step, shot jump, loop, slow speeds, `?t=`), served with byte ranges. `render.render` and `render.ends`
  take fps/crf/preset (defaults unchanged). goat-on-my-car: preview in 87 s on 4 cores; forensics on the preview say
  sync +0 ms at both ends, 0 findings; fades checked by brightness and loudness. The process is now: review and fix
  on previews, send the preview MP4 itself with the reply, render the master once a preview is approved (make-video
  skill step 10 and 11, RULES "Process", README, CLAUDE.md).
- State: on main. The blank example still renders its master with 0 findings.
- Next: nothing pending. A vertical (phone-frame) preview would need a vertical film; none exists yet.

## 2026-12-11 09:50 (Brasília) · Claude Code cloud thread, Opus 5.5 · Desk shots after the owner's second review
- Did: `props.push_button` (a real 3D push button with a label plate); `late-night-desk` gets a desk top plane
  (`A['top']`), a monitor foot on it, mugs in one row with no overlaps and no half-faded mug at rest; RULES: things on a
  table stand on its top, held things are gripped (`figure.grip` + `hand_over`), pressed buttons are real buttons.
- State: scenes --check passes, catalog --missing 0.
- Next: nothing pending in the kit from these notes.

## 2026-12-11 08:40 (Brasília) · Claude Code cloud thread, Opus 5.5 · Owner's notes on the comic-panel film
- Did: every note became kit code and a rule. `lyrics` style `'outline'` (comic lettering, no plate: plates hid the animation); `widgets.stamp` centres its word on its own ink, `core.ink_box` / `core.text_mid` centre any symbol; `comic.inked` grows its box when a drawing reaches the edge (raised hands were cut flat) and never on a sliver at the screen edge; `figure` gains a head roll (`tilt=`), `figure.groove(t, t0, t1, beats)` (a slow sideways sway that lands on the beats) and the `'enjoy'` face (eyes shut); `render` adds `FADES = (in, out)` to the delivered file after the checks and forensics; `comic.panel` uses the film's eased k as given. Rules in RULES (Layout, Characters, Places, Motion), README and the make-video skill.
- State: on main. The film re-rendered with all of it.
- Next: a groove for other bodies (mascots, robots), and a sheet that shows it.

## 2026-12-11 08:20 (Brasília) · Claude Code cloud thread (Opus 5.5) · Hair on the sides of the head
- Did: the owner asked whether people with no hair on the sides of the head were a haircut. It was a gap: in
  `figure._hairline` the line came down to the sideburn only between 72 and 92 degrees round the head, which in a
  front view is the last few pixels of the outline, so every short style (and buns, ponytails, afros, locs) read as
  a shaved undercut from the front. The side now drops from the temple (about 36 degrees) to a sideburn at a fixed
  height (`sideburn=`, also lower in profile, in front of the ear), whatever the front hairline. New check
  `side_hair_report` (44 failures before, 0 after; run by `python -m motionkit.figure`), new sheet `heads_sheet`
  (`-heads.png`, every head at six angles, also `docs/img/figure-heads.jpg`), a rule in RULES (Characters) and the
  README row. Every other figure check and `styles --check` still pass.
- State: on main. Heads look different from the front on purpose (side hair); the mullet keeps its short sides.
  Seen as still sheets only; hats, outfits and the hair-in-motion sheet were looked at.
- Next: nothing required; from behind, short styles still end in a straight edge over the nape.

## 2026-12-11 02:10 (Brasília) · Claude Fable 5.2 (cloud, lead plus sub-agents) · Characters: robots, animals, mascots, more people
- Did: three new modules, each with one command that draws its sheets and runs its checks, and sheets in `docs/img/`:
  `motionkit/robots.py` (`python -m motionkit.robots out/robots.png`: a screen face with the 16 expressions and machine
  states, six kinds, 13 poses, walk/roll/hover from distance, `walk_to` with planned footfalls, an IK arm, swarm,
  conveyor, pet, drone with a slung load, tools on the wrist, crane hook, landing pad), `motionkit/animals.py`
  (`python -m motionkit.animals out/animals.png`: 13 kinds from one quadruped rig, walk/trot/gallop with planted
  feet, poses, expressions, birds, fish, herd, flock, leash, `ride` with a person from the figure rig) and
  `motionkit/mascots.py` (`python -m motionkit.mascots out/mascots.png`: 12 bodies with measured attach points, 18
  gestures, accessories, emotes, walk/run/scoot/jump, `meet`, `crowd`, `say`, the `Mascot` class). `figure.py` gained
  `run`, `jump`, `stairs` (climb only), `turn_step`, `sit_down`, `with_arms`, `drive`, `walk(energy=)`, 12 everyday
  poses, hand shapes (`handR=`/`handL=`) and anchors (`seat_y`, `grip`, `held_between`, `pedal_foot`, `wheel_of`);
  the old sheets are pixel-identical. README rows, about 40 rules in RULES (Characters) and gallery entries in
  `site/demos.json` came with them.
- State: on main, every module's checks pass. Nothing was watched in motion: stills, strips and numeric checks only.
  A second round was cut short by a usage limit after a few minutes. Only the robot tools from it landed (their
  sheet `robots-tools` is not in `docs/img/` yet: two captions collide on it).
- Next, in order of value: (1) people follow the active style's line, texture and palette (`figure.person` is still
  flat in every manner; a half-done attempt exists outside the repo); (2) a character reel so the motion can be
  judged at speed (a 355-line draft exists outside the repo, not rendered); (3) animals read as boxes on stick legs:
  an anatomy pass (thigh, shoulder, hock, paws, body curve), then a walking 3/4 view; (4) mascots: the front walk
  is a shuffle, `sit` splays the legs, half-blends of `think`/`facepalm` cross the face; a first try at a fix made
  `sleep` to `dance` jump 99 to 182 px in one frame and was not landed; (5) robots: distinct heads per kind,
  `walk_to` waypoints, the android's stiff arms; (6) stairs: first and last step and the descent.

## YYYY-MM-DD HH:MM (Brasília) · tool and model · short title
- Did: what changed, with links
- State: where things stand now
- Next: what is left, and who decides
```

## 2026-12-11 02:00 (Brasília) · Claude Fable 5.2 (cloud thread, motion area, second half)

- Did: four more modules on main, each with a named demo reel whose checks and file forensics are clean:
  `motionkit/moves.py` (14 entrances, 11 exits, 12 emphasis moves round any drawn block; `examples/moves-reel`),
  `vfx.py` round two (explosion, firework, confetti, splash, bubbles, arc, ten emote marks; `examples/vfx-reel-2`),
  `motionkit/lines.py` (draw-on, write-on, hand marks, arrows, callouts, connectors, pulses; `examples/lines-reel`),
  `motionkit/data.py` (rolling counter, ring, donut, gauge, line chart, ranking, timeline; `examples/data-reel`).
  README, `docs/CRAFT.md` section 5 and `site/demos.json` carry each one.
- Stands: contact sheets were looked at; nothing was watched at speed or heard. The data reel lists one meant
  forensics finding (a fast counter gains a digit within a frame). The site shows stills only: the reels are not on
  the `demos` release (an agent in this container cannot upload release assets).
- Next: upload the reels to the `demos` release and switch their site entries to video; ideas not started:
  liquid shapes (wave fill, blobs, drips), drawn light (lens flare, god rays, long shadows), a faster `fx._sample`.

## 2026-12-11 02:10 (Brasília) · Claude Code cloud thread (Opus 5.5, then Fable 5.2) · Comic-panel style, page seam, new widgets and scenes
- Did: a 3:25 music film in a new comic-panel look drove these into the kit: `motionkit/comic.py` (panels, inked outlines that boil by blending two drawings, halftone, sfx lettering, balloons, focus lines) and `styles/comic-panel`; `transitions.page` (page-turn seam, in storyboard SEAMS and the docs); `camera.swing`/`swing_at`; `amb.swarm`; widgets `lens`, `receipt`, `receipt_strip`, `credit_card`, `key`, `padlock`, `stamp`, `count`; scenes browser-devtools and social-feed (new). (This session also built map and sky-space; another agent's versions landed on main first and were kept, the film keeps its own copies beside it.) Checks: the safe check counts a clipped picture only where it shows and reports by tag and time span. RULES gained five bullets (push ends on a rest frame, clipped pictures, captions over busy text, big slides eased once over 0.45 s, a number that gains a digit). The film rendered with 0 check findings and 0 forensics findings.
- State: on main, merged with the other agents' work that landed meanwhile. comic-panel stays `recipe` until its first film is approved. The film was rendered before the merge.
- Next: gaps the film found are in its `kit-notes.md` (a kit helper that blends two faces, several framings per scene, a typed-text kind forensics know about). A neutral comic-panel example film for the README once the style is approved.

## 2026-12-11 00:05 (Brasília) · Claude Fable 5.2 (cloud thread, styles area) · Visual styles: manners, finishes, 63 built looks
- Did: a brand now picks its drawing manner and its finish. `motionkit/manners.py` (23 manners: marker, crayon, hud,
  blueprint, terminal, cutout, wash, glass, soft3d, neon, leaded, notebook, shapes, memphis, gradient, deco, retro,
  shadow, outline, terrazzo ...; `look.block/ink/title/backdrop` ask the manner first), `motionkit/finish.py` (steps
  applied by `finish.apply` in a film's `post()`: pixelate, one_bit, duotone, engrave, dust, crt, gloss, tint,
  ascii_art, stitch, old_film, mosaic, led, false_colour, letterpress, spray, photocopy, facets, knit, studs, felt,
  stipple, glitch, instant,
  plus the fx ones). New status `built` (brand + manner + finish + sample sheet in the repo, no approved film yet).
  63 built styles in `styles/`, each with `brand.json`, `style.md` (palette, line, type, texture, motion, watch for),
  open-licence fonts with their licence text, and a sample sheet `docs/img/style-<name>.jpg`; all of them together
  in `docs/img/styles-built.jpg`. `python -m motionkit.styles --sheet|--frame|--check` draw and check them.
  `style.use(S)` makes a loaded brand current again (one film, many looks: `examples/style-reel`). The site lists
  them with their sheets. Every sheet was looked at; pixel art, chalk, typed characters and cross-stitch also at
  full size.
- State: on main, `styles --check`, `catalog --missing`, `build_site` and `check_history` clean. Known limits: people
  (`figure.py`) are drawn with their own flat colours in every style, they do not take the manner (in line manners
  and palette finishes they stand out; dark trousers vanish on dark pages); the grid finishes (typed characters,
  cross-stitch, mosaic, LED board, knitted, toy bricks, low poly) only carry display-size type; the style reel's
  MP4 was handed to the maintainer, not uploaded.
- Next: let `figure.py` and `faces.py` fill and stroke through `look._manner('block')` so characters join a style;
  a first real film in any built style makes it `ready`; a 5-second demo per style for the site needs the
  maintainer's OK and an upload; `synthwave-80s` is still a recipe (its manner is `neon.py`).

## 2026-12-11 00:00 (Brasília) · Claude Fable 5.2 (cloud thread, motion area) · VFX, kinetic type, seams, easing, frame effects, camera
- Did: six pieces, each with a named demo film whose `--check` and file forensics are clean: `motionkit/vfx.py` (21 drawn
  effects: ring, rays, pop, sparks, puffs, dust, impact_star, bolt, glint, shine, swoosh, smoke, fire, embers, rain, snow,
  streaks, focus_lines, ribbon, beam, spotlight; `examples/vfx-reel`), `motionkit/kinetic.py` (12 type moves;
  `examples/type-reel`), nine shape seams in `transitions.py` (panels, slide, blinds, clock, tiles, dots, doors, spin,
  glitch; `examples/seams-shapes`), `motionkit/ease.py` (all curve families, bezier, spring, steps, Keys, Path, arc;
  `examples/ease-reel`), fourteen momentary frame effects in `fx.py` (zoom_blur, chroma, shockwave, bulge, ripple,
  mosaic, blur, tilt_shift, streak, leak, letterbox, spot, grade, negative; `examples/fx-reel`), six camera moves
  (roll, handheld, follow, crash, vertigo, orbit; `examples/camera-reel`). README, CRAFT §5, the make-video skill and
  `site/demos.json` (a contact sheet per reel) follow. Sheets looked at; nothing watched at speed or heard.
- State: on main. The reels' MP4s are not on the `demos` release (this box cannot upload release assets), so the site
  shows their sheets only; the 1080p files were handed to the maintainer.
- Next: upload the six reels to the `demos` release and switch their site entries from `still` to `video`; use the
  new pieces in a real film (a shockwave and a crash zoom on a chorus hit, `kinetic.stack` for a title card);
  `_sample` in `fx.py` is the slow part of bulge/ripple/shockwave (about 0.5 s a 1080p frame) if a film leans on them.

## 2026-12-11 02:05 (Brasília) · Claude Code, Claude Fable 5.2 (cloud) · Places: vehicles, buildings, props, nineteen scenes, a places tour
- Did: three new modules, each with a sheet command and anchors, no words: `motionkit/vehicles.py` (five kinds of car from the side, the front and the rear, left-hand drive in every view; bus with a kerb and a street side, truck, bicycle, motorbike, a plain `rider`, `roof_kit` for a taxi, a police car, an ambulance or a rack, `train` and `track`, `plane`, `car_top`), `motionkit/buildings.py` (house, shop, apartment, tower, skyline, trees, street lamp, traffic light, road signs, bus stop, bench, fences, road with a crossing), `motionkit/props.py` (living room, kitchen, shop, bedroom, office, cafe and counter furniture; phone, laptop, monitor, whiteboard, cups, stamp, binders, stanchion). Nineteen scenes made `ready` with them: street-car, living-room, coffee-kitchen, shop-shelf, doorstep, on-call-bedroom, cowork-cafe, meeting-room, open-office, service-counter, keynote-stage, investor-boardroom, sky-space, map, and five new ones: road-trip (the world scrolls past a car in layers), city-street (an avenue, traffic both ways, a bus), train-station (`train` 0..2 arrives and leaves), airport-apron (`flight` 0..1 rolls and takes off), junction-above (a crossroads from the sky, the lights take turns). `examples/places-tour/film.py`: a 24 s review film of six of these places with the kit's people. Rules added in RULES (Places); README, `scenes/README.md`, the gallery (`site/demos.json`) and the sheets in `docs/img/` updated.
- State: on main. `python -m motionkit.scenes --check`: 30 ready, 0 problems, both formats; `python -m motionkit.catalog --missing`: nothing; `render examples/places-tour/film.py --check`: 0 findings in 16:9 and 9:16, `pace`: 0 quiet stretches. Every sheet was rendered and looked at, landscape and vertical. Not checked: no video file was rendered or watched, so motion (wheels, traffic, the takeoff, the lights' turns) was judged from still frames and strips only; the places tour has no row in `docs/VIDEOS.md` or the gallery because it has no rendered video; the last three scenes were seen on their own sheets but not inside a film with people.
- Next: render the places tour with its music bed for the owner to watch, then add it to the gallery; people on the train-station and airport anchors in a film; a top view for bus and truck; a gridlock option for junction-above (cars stuck in the box); the recipes still open belong to other areas (ai-mascot-room, dashboard-wall, document, inside-the-computer, launch-button, timeline).

## 2026-12-10 (Brasília) · Claude Opus 5.5 (cloud, Claude Duet) · fx.glitch_slices for #18
- Did: `motionkit/fx.py` gained `glitch_slices(fr, k, seed, bands, px, split)`: bands shoved sideways from a seeded generator, an optional colour split per band, mirror-filled so no edge shows; CRAFT §5 names it for a digital break. Tested in numpy (same seed gives the same pixels, edges and tiny frames, about 3 ms a frame at 1080p); nothing rendered (no cairo in the cloud box).
- State: on main. First opened as draft PR #41 on a branch; the owner chose to put it on main instead, so the PR is closed and the branch deleted.
- Next: the owner reviews; a strip of frames around one hit in a real film (`--sheet ... --frames`) before it is used.

## 2026-12-10 20:40 (Brasília) · Claude Opus 5.5 · Owner's last notes on the synthwave film
- Did: two rules in RULES (Motion): a body part that pushes a thing moves with it (foot and pedal), roadside things travel from the horizon on a moving road; `night-drive.roadside(p, side, gap)` returns a sign's place and scale on its way past. The film itself was approved without re-rendering these.
- State: on main. synthwave-80s can become `ready` once a neutral example film and a preview exist (its first film is approved).
- Next: a `pedals` prop with a foot rig that shares the press curve; a neutral synthwave example film.

## 2026-12-10 17:00 (Brasília) · Claude Opus 5.5 · Car redrawn from every angle, steering wheel, road verge
- Did: after the owner's review of the synthwave film: `night-drive.car_rear` redrawn as an 80s convertible from behind (windshield, bucket seats, tail-light band, bumper, exhausts) and `road_x()` so roadside props stay on the verge; `car-dashboard` wide layout shows the gauge through a new `widgets.steering_wheel`; `car-seats` is now an open convertible with a hood, windshield frame and rear deck; `scenes.tone('metal')` default. Two rules in RULES (Places). Scenes check 0 problems; film checks 0 findings.
- State: on main. synthwave-80s still `recipe` until the film is approved.
- Next: same as the entry below (camera angles, mascot expressions, app-screen props).
- Later the same day: `car_rear` draws the steering wheel ahead of the left seat (`wheel=-1`, left-hand drive) after the owner saw the driver on the wrong side from behind; rule added in RULES (Places). Then three more owner remarks became rules: a limb belongs to a body, a prop makes sense where it is (Characters), a solid object is one colour shaded (Places).

## 2026-12-10 13:30 (Brasília) · Claude Opus 5.5 · Synthwave manner, car scenes, speedometer, glyph check
- Did: a 2:38 music video in the synthwave-80s look (a film outside the repo) built `motionkit/neon.py` (neon strokes, tube and chrome type, scan reveal), the style's brand and four OFL fonts, three scenes that share one car (`night-drive`, `car-dashboard`, `car-seats`), widgets `speedometer` (unit plate flips or jams, needle on its end stop, cracked glass), `modal`, `post_it`, `ticket`, `search_box`. The safe check now lists characters a font has no glyph for, and text extents are measured in device space (rotated text logged an inflated box). RULES and AUDIO gained the lessons (glyphs, lyrics off faces, `slam` only for short lines, seams on a pickup in OFFBEAT, Suno stage directions and relabelling). The make-video flow was used end to end: storyboard check, pace report, three outside reviews (21, 18, 22 of 30).
- State: on main. synthwave-80s stays `recipe` until its first film is approved; then it needs a neutral example film and a preview.
- Next: a cockpit with more camera angles (reverse, over the shoulder), a mascot expression set, a softer `slam` entrance, an "app screen" prop (kanban, dialog).

## 2026-12-10 11:45 (Brasília) · Claude Opus 5.5 · Creativity checks: storyboard check, pace report, outside review
- Did: `motionkit/storyboard.py` checks `storyboard.csv` (pace, neighbours that differ, prop, verb and hits in every shot, a running object that grows, three ideas per line, kinds of seam); `motionkit/pace.py` lists stretches of a film where nothing lands for 5 s; `docs/REVIEW.md` is the brief for a reviewer that did not write the film (score out of 30, bar 22, twice per film); `docs/craft-example.md` with `docs/example-storyboard.csv` walks one invented song through it, with two real review rounds (21 then 22 of 30); CRAFT gained the ideas round, one running object in one place, and "when the kit falls short" (`kit-notes.md`); the make-video skill, README, AGENTS.md and CLAUDE.md follow, and AGENTS.md tells any agent to use the skill.
- State: on main. Every example passes the storyboard check only once it has a storyboard; the old examples have none. The pace report on the existing examples finds 1 to 2 quiet stretches each.
- Next: test the skill end to end on a new film with a non-Claude agent; build the props the example's reviewer listed (overtime timer, calendar invite, deploy line, split screen).

## 2026-12-10 10:55 (Brasília) · Claude Opus 5.5 · Flat by default, craft guide, flat-vector ready
- Did: a two-minute Christmas music video made with the kit led to: flat as the default look (no offset drop shadow; it stays an opt-in of sticker and midnight-pop), `lyrics.Block(style='band')` so lyrics read on a solid strip without a shadow, `docs/CRAFT.md` (story, scene variety, what goes in a shot, effects, checks) linked from the make-video skill, the README prompt and `CLAUDE.md`, new rules in `docs/RULES.md` (lyric columns, the common pops and their fixes, awnings above heads, trucks parked beside doors), and `styles/flat-vector` promoted to ready with its tokens, fonts and preview.
- State: on main, `tools/check_history.py` clean. The film itself is not in the repo.
- Next: harvest the film's reusable places into the recipe scenes they match (doorstep, living-room, shop-shelf, street-car, ai-mascot-room); synthwave-80s and future-interface are the suggested next styles.

## 2026-12-10 08:00 (Brasília) · earlier agents · Transitions, file checks, demo site, catalog
- Did (from the commit log): transitions centred on bar lines, forensic checks on the rendered file, a GitHub Pages demo site, a video catalog (`docs/VIDEOS.md`), and a series of figure fixes (hats, collars, sashes, shoulders, poses) on 9 Dec.
