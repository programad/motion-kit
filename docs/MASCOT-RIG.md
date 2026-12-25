# Rigged mascots and lip sync (exploration, Dec 2026)

The question: can the kit animate mascots the way Rive and Spine do (for children's songs, talking mascots,
characters that feel alive) and sync their mouths to a spoken or sung voice in English and Portuguese?
Short answer: yes. The pieces that matter are now in the kit as `motionkit/rig.py` and `motionkit/lips.py`, tried on
one original mascot in `examples/mascot-lab/`. This page says what we learnt from Rive, Spine and Live2D, what
was built, how good it is and what comes next.

## What the tools do that our drawn characters did not

| idea | Rive | Spine | Live2D | our kit before | now |
|---|---|---|---|---|---|
| bones in a tree, poses as offsets | yes | yes | (deformers) | each character its own maths | `rig.Skeleton` |
| bones bend a vector outline (anchors and handles weighted) | yes | images only | no | parts hinge separately | `rig.Skin`, auto weights |
| mesh / warp deformation | meshes on images | weighted meshes | warp + rotation deformers | none | `rig.Warp` lattice on any path |
| IK | yes | yes (+ stretch, softness) | no | per-character | `rig.ik2` |
| physics for secondary motion | scripting only | physics constraints (4.2) | physics | eased guesses | `rig.Spring` (inertia, stiffness, damping, wind) |
| blend / state machine | state machine, blend states | AnimationState mixing | parameters | `gesture_at` per module | `rig.States`, `rig.mix`, `rig.keys` |
| a runtime that draws live | yes (`.riv` runtimes) | yes | yes | renders to MP4 | `rig.RecordCanvas` + `rig.player_page()` |
| lip sync | viseme inputs fed by code | none built in | none built in | letters as sounds | phonemes + loudness + Rhubarb |

The lesson from all three: **one continuous skin deformed by a few bones, plus physics on the loose parts, plus
cross-faded states** is what makes a mascot read as alive. Hinged pieces, keyed by hand, read as a puppet.
Rive's edge over Spine for us is that its bones bend *vector* paths, which is exactly what cairo draws, so we
copied that model rather than Spine's image meshes.

## What was built

- `motionkit/rig.py` (`python -m motionkit.rig` runs its self-tests): skeleton, skinned Bezier shapes, warp
  lattice, two-bone IK, spring physics and a damped follower that are both simulated from t=0 at a fixed step and
  cached (so a frame drawn alone, as `live` and the page do, equals the same frame in a run), keyframes with
  eases, pose mixing, a state machine with cross-fades, and a canvas that draws with cairo or records vector
  frames for a web page that plays them live with sound.
- `motionkit/lips.py` (`python -m motionkit.lips` self-tests): Rhubarb's nine mouth shapes (Preston Blair's
  cartoon set); three sources for them: letters (the old way), **espeak-ng phonemes** spread over each word's
  time (stressed and long vowels longer, so a sung note holds its vowel), and **Rhubarb Lip Sync** on the audio;
  a loudness envelope that scales the jaw; a damped spring on every mouth parameter, lips leading the sound by
  35 ms, closures (m, b, p) held long enough to read.
- `examples/mascot-lab/`: four original mascots (review sheet: `docs/img/mascot-lab-cast.jpg`) and eleven clips
  (`lab.py`): the rig made visible, idle, hop, jump, wave and IK reach, eight feelings through a state machine,
  a sung English line danced on its tracked beats, a pt-BR spoken line, and three lip-sync methods side by side.

## Round 2: soft and borderless (owner remark, 18 Dec)

The first mascot (Sprout) had thick ink outlines and noodle arms; the owner called it terrible: "full of hard
borders, that's not how Rive mascots work". So we studied Rive itself:

- **Their code** (github.com/rive-app/rive-runtime, MIT): skinning is the same linear blend as ours (bone world x
  inverse bind, up to four bones a vertex, weights in 8 bits); keys ease with cubic curves or an **elastic ease**
  (ported as `rig.elastic_out`, `'elastic'`/`'bouncy'` in `rig.keys`); blend states mix animations by an input
  (1D and direct), and joysticks scrub two animations from an x/y input: **a head turn or a look in Rive is
  key poses drawn by hand and blended**, not geometry. Rive has no physics; secondary motion is keyed or scripted.
- **Their sample characters** (the `.riv` files in rive-runtime and rive-wasm, played with `@rive-app/canvas` in
  headless Chromium and filmed as strips): a soft bird, a kids' monster, three avatars, a juice glass, a soldier.
  The cute ones share: no outlines, form from tone (shade, highlight, gradients), big eyes with two highlights,
  tiny limbs, one round head-body, a loop that never stops (bob, sway, blink, a happy squint), and overshoot on
  every change.
- **What changed here**: Pom replaces Sprout (`examples/mascot-lab/cast.py`): borderless, flat or soft (radial
  gradients, `soft=True`), nub arms that aim and trail (a damped follow per arm), a jiggling body (an underdamped
  follow on the squash), lagged lean/nod/turn, a springy tuft and ears, eyes with a rising lower lid when it
  smiles, brows that appear only when they act. Canvases gained `gradient()` (cairo and the web player).
- Not reached from here: rive.app's community library (the network blocks it). The sample files are third-party
  art in Rive's repos: studied, not copied or shipped.
- Next for the look: hand-drawn key poses for the turn and the look, blended by an input like a Rive joystick.

## Round 3: four flat mascots and a guides switch (owner: "still terrible", 18 Dec)

Pom's gradients, highlight blob, shark-fin tuft and long tube arms read as cheap. `cast.py` is now one `Mascot`
class over short design records (`DESIGNS`): Pom (bear cub), Pip (chick, a beak that sings), Mochi (bunny, long
two-segment spring ears) and Fig (frog, eyes in bumps). Each is one flat body with a thin shade band at the base,
low close eyes (white or glossy dots), a small mouth, stub arms, small feet. A new mascot is ~6 lines of numbers
plus its colours in `brand.json`. Captions and the rig overlay go through `cv.guides()`; the page hides them
unless "Guides" is ticked. The owner's verdict on these four is open.

## Round 4: whole characters posed in 3D (owner: arms "hanging in different colors", "more complex mascots", 18 Dec)

The four flat mascots were front-view blobs: a face that slid sideways for a "turn", stub arms pasted on in a second
tone. The owner asked for more complex mascots and for all the angles, positions and cycles. Rive and Spine get
angles from an artist who draws the front, three-quarter and side views and a blend between them. We have no artist
in the loop, so `motionkit/puppet.py` goes the other way:

- A character is **balls and soft tubes in space** (pelvis, belly, chest, head, snout or beak, ears, tail, arms and
  legs with elbows and knees, hair, extras), described by one design dict. `turn` (degrees) rotates it; an
  orthographic projection flattens it; parts are painted back to front by depth. Front, three-quarter, side and back
  come from the same numbers, and a walk made once is right from every side.
- The **face is laid on the head's surface** (`Blob.wrap`, `Blob.disc`): eyes, lids, brows, cheeks and mouth turn
  with the head, squeeze near its edge and hide behind it. Two cartoon cheats: the mouth and the eyes slide a little
  toward the viewer, so a profile keeps a whole eye and a mouth.
- **Arms belong to the body**: the body's colour, starting inside the shoulder, beside or behind the torso at rest;
  in front of it they leave a soft contact shade. The head does the same on the chest, the snout on the face.
- **Hands and feet are placed** (3D two-bone IK with a hint for the elbow or knee); limbs are rubber hoses through
  the joints. `walk` and `run` plant the feet and move everything else from the cycle's phase; `idle`, `wave`.
- Tail, ears, hair, a scarf's end and a hat's bobble **follow their place with weight** in 3D (`rig.Follow`, exact
  for a frame drawn alone) and keep their length.
- `rig.hull` (circles plus the bands between them) replaces `rig.tube` for limbs: it stays whole when a limb points
  at the camera. A recording stores a hull as three numbers a circle and every path once, which took the lab page
  from 239 MB to 44 MB.
- The web player loops silent clips and has a **pointer-follow** clip type (a grid of stills picked by the pointer).

What the first sheets taught (mistakes worth keeping):
- Ears drawn by depth covered the eyes from the front; ears go behind the head, always.
- A stub arm cannot wave past a big head: arms need to reach beyond the head's half width (or the wave is hidden).
- A leg longer than the hip height stands with bent knees; set leg length to hip height minus the foot.
- A separate face form (skin under hair, a penguin's white face) flickers if sorted by depth near profile; it is
  drawn after the head until it is clearly behind.
- A nose and a mouth drawn ON a snout vanish in profile: the nose is a ball on the tip, the mouth slides round.
- Path data explodes with circles as Beziers; record primitives, not paths.

Open: clothes are colours by part (no collar, no skirt); hands are mittens; no fingers; the side view of a body
with the arm over it reads only by the contact shade; nobody has watched the cycles at speed; a pose editor with
sliders (a live page that re-poses on the Mac) would make fine tuning by the owner possible.

## Round 5: merged, designed shapes and a paint order that never flips (owner: "just ellipses", "violent" layer changes, 18 Dec)

- **Why it popped**: round 4 sorted parts by depth every frame, so two parts at nearly the same depth swapped from
  one frame to the next. Rive cannot blend draw order either (its docs: draw order keys are hold keys, "Draw Order
  cannot be interpolated"); a Rive artist keys the switch on a frame where it does not show. We have no artist
  placing those keys, so the order is now **fixed** (body level, head level, arms in front) and a part that changes
  side is drawn behind always and in front with an opacity that follows its depth: a dissolve over a few frames.
  Rest poses are biased so nothing sits half way.
- **Merging**: all forms of one colour at one level become one area (`puppet.merge`, shapely): their union, then a
  closing (grow, shrink) that fills inward corners with a curve. Ears flow into the head, the dinosaur's snout into
  its head, arms, thighs and tail into the body, a child's bunches into her hair. It is vector all the way (no
  raster, no shimmer). Occlusion inside one colour is told by the contact shade only.
- **Shape shifting**: `head_shape` gives a head a designed outline for the front and one for the side, blended by
  the turn (the fox's cheek tufts slide and become one tuft at the back of the jaw); `plate` stands a designed flat
  shape in space (pointed ears, back spikes, the chest tuft) and keeps a minimum width edge on; `Blob.patch` makes a
  face a region of the head's surface that closes against the outline as the head turns, sliding a little slower
  than the head.
- **The pop check** (`lab.py --pops`) compares neighbouring frames at quarter size, erodes what changed so moving
  edges vanish and counts what is left. First run: a face region that jumped near the back view, a dance pose that
  jumped on every bar, and the old face dissolve; all fixed. It does not see pops smaller than about 24 px.
- Recordings: a fill can carry an offset, so a shade band reuses its outline's path.

Still basic, said plainly: bodies and limbs are still balls and hoses under the merge, hands are mittens, feet
are ovals, tails are tapered hoses, and every design here was written as numbers by an agent that cannot watch it
move. The engine can now carry designed outlines; the designs themselves are the weak part.

## What real Rive mascots are made of (files taken apart, 19 Dec)

The owner asked how the Duolingo mascot and others are made, and whether they are SVGs. A `.riv` file was read
object by object with the type tables in rive-runtime (`include/rive/generated`), on the sample files in rive-app's
own repositories:

| file | what the character is | drawn shapes | hand-drawn paths | path points | bones | clips |
|---|---|---|---|---|---|---|
| `spotify_kids_demo.riv` (furry monster) | flat vector art | 79 | 65 (+19 ellipses) | 237 | 8 | 8 |
| `joel_v3.riv` (person) | flat vector art with strokes | 108 | 121 | 596 | 22 | 4 |
| `hero-v6.riv` | flat vector art | 122 | 70 (+65 ellipses) | 447 | 66 | 17 |
| `birb.riv` (bird) | 16 PNG pictures of a 3D render | 1 | 0 | 0 | 11 | 0 |

- A Rive mascot is **an illustrator's drawing**: dozens of Bezier paths placed by hand (the same thing an SVG
  holds; Rive imports SVG and stores the paths in its own binary file with bones, animations and a state machine).
  It is not built from primitives. The monster's fur is about thirty overlapping tufts in one colour plus thin
  darker curves for the folds; its face is cut by clips.
- The soft "3D" mascots are not vector at all: pictures cut into parts and moved by bones.
- They are drawn for ONE view. None of these files turns the character round; a second view is a second drawing.
- Few bones (8 for the monster). The quality is in the drawing, the motion in a handful of timelines blended by
  joysticks (`Squash&Strech Joystick`, `Arm1_Joystick`, `Hair_Joystick`, `Blink_Joystick`).
- Duolingo: its characters ship as Rive files inside the apps (its blog: one runtime file per character, 20+ mouth
  shapes, separate states for body and mouth; Lily's video call file is under 1 MB with nested artboards for head
  and body). Its still illustrations on the web are SVG. Its files are not public and are its own property: study
  only, never copy.

What it means here: the puppets are about a dozen generated forms each, a real mascot is 80 to 120 drawn shapes.
The next step is art first: a mascot drawn as real vector paths for one or two views (an SVG), and a binder that
hangs those paths on the rig's bones, instead of more generated geometry.

## Duolingo's web characters taken apart (19 Dec, from a Mac)

The cloud box could not reach them; a browser on the owner's Mac could. duolingo.com's home page plays its
characters as **Lottie** (After Effects exported with Bodymovin, JSON drawn as live SVG by lottie-web), with an SVG
still of each as the poster. The app characters are Rive (above). Files were read for numbers only, in a scratch
folder, and deleted; none is in this repo and none may be (their property).

| Lottie on the home page (11 files) | range |
|---|---|
| layers per animation | 14 to 473 (typical 110 to 220) |
| layers parented to another layer (the rig) | 31 to 86 % (most 55 to 70 %) |
| hand-drawn paths | 28 to 509 (typical about 100) |
| path points | 154 to 3316 |
| paths keyed as shapes (redrawn at key poses and morphed) | 4 to 215 per file |
| fills / gradients / strokes | fills nearly everywhere, 0 to 3 gradients, strokes only for thin lines |
| bitmaps | none |

What the eye sees in the stills (close crops looked at):
- **No outlines, flat fills, one darker tone for shade** (a hair shadow, an inner sleeve), almost no gradients. The
  same manner as ours; the gap is not the manner.
- **Designed silhouettes, not balls**: heads are rounded rectangles and slabs, torsos are wedges, limbs are long
  tapered hoses ending in mitten hands. Every shape has a straight side against a curved side.
- **Pushed poses**: arms fully out, legs in a big stride, body leaning 20 to 30 degrees. Read as a silhouette
  in black, every pose is clear. Ours keep the arms near the body and the body upright.
- **Faces carry the acting**: big white eyes, often different sizes, pupils pushed to a side, one strong brow, a
  mouth that is a large dark shape with a tongue. Ours have small eyes in the middle of a round face.
- **Motion = parenting + shape keys**: a layer tree moves the parts, and the animator redraws the outline at key
  poses (path keyframes) where a bone would bend it. There are no bones and no turnarounds: each view is drawn.
- **Always in a scene with a prop** (a phone, a telescope, cards, a scooter) that the character touches and pushes.

For the kit: drop the round-ball default for designed outlines with straight and curved sides; pose
with silhouette tests (a pose must read filled black); faces with large, asymmetric eyes and a big mouth shape; let
an outline be keyed at poses (shape morph) as well as bent by bones; draw a second view instead of turning one.

## Round 6: a drawn mascot (owner: "hundreds of parts... the same level of quality", 19 Dec)

`motionkit/drawn.py` is the art-first path. `pen` places vertices like Rive's pen (x, y, corner radius), `Art` is a
layer tree painted in the order of `add`, shapes can be clipped by another shape (shade, tongue, pupils), an outline
redrawn with the same vertices is a key that morphs (`keys=`), `limb` is a soft two-bone arm to a hand part,
`act` goes from pose to pose with a dip and an overshoot. `examples/mascot-lab/capi.py` is the first drawing: a
capybara with a ukulele and a mandarin on its head, 151 shapes and 563 points on 23 parts, 12 keyed outlines, one
view. `Capi` adds breath, blinks, trailing ears, fruit and scarf, and keeps the paws on the ukulele.
Clips: `capi`, `capi_act`, `capi_sing` (mouth keys open, wide, round, tongue from `lips`), `capi_parts`.

Limits, said plainly: one view only (a second view is a second drawing, as in Rive); the arms are still soft tubes;
no walk yet; the drawing was made by an agent from stills and has not been watched in motion by it.

## Round 7: one organic body (owner: "parts look disconnected", 19 Dec)

What Rive does, read from `rive-runtime` (`src/bones/skin.cpp`, `tendon`, `weight`, `clipping_shape`) and from
`joel_v3.riv`: the chest's contour, colour, light and detail paths are all skinned to the same three bones
(Hips and two more), the head's contour, face and beard to the same two (Head, Beard), each vertex weighted to up
to four bones; details are clipped (`Chest_detail` by the chest light, teeth by the mouth). So a region is never a
rigid sticker turning on a pin: all its layers deform together, and the joins are hidden inside one colour.

Here, in `motionkit/drawn.py`:
- `art.skin(colour)`: every shape and limb marked `skin=` becomes one outline (union, inward corners filled, small
  holes closed). Capi's body, head, ears, tufts, feet, arms and paws are one fur shape; the head and the arms are
  painted again in their place in the order, so the seam is never seen.
- `art.bend(part, base, top)`: the part's shapes follow a spine of constant curvature (`bend` degrees in the pose);
  children and hands ride the spine at their pivot. A lean is now a curve.
- limb shade is clipped by the body, clips can be several (`clip=('vest_l', 'body')`), `tag=` and the pose's `wear`
  put on a vest (cut by the body) and glasses (children of the eyes and head).
- Rive's newer soft shading (feather) has no equivalent here yet: shade is still a flat darker shape.

## Round 8: any mascot from a spec (owner: "a framework where I can ask for a mascot", 19 Dec)

The owner asked for the general case: any animal, child, person or vehicle, made by an AI from a request, for
kids' stories and educational songs, from "tons of presets on body parts".

![Six mascots and three vehicles built from specs](img/mascot-lab-crew.jpg)

- `motionkit/character.py` is the contract: the part builders (`eye`, `mouth`, `hand`, `shade`), `Character`
  and `Actor` (breath, blinks, trailing parts, hands kept on what they hold, wheels that turn), `standard_poses`
  (six poses scaled to the character's own measures), `say` (lip sync for any mouth), `travel` (a walker steps, a
  roller turns its wheels) and `audit` (what a drawing still lacks, as plain sentences).
- `motionkit/presets.py` is the part library: 6 heads, 5 bodies, 7 ears, 3 muzzles, 5 noses, 6 hair, 3 feet,
  4 tails, 3 marks, 6 clothes, 5 accessories, and `vehicle` (car, truck, bus). `build(spec, pal)` returns a
  Character of 100 or more shapes with one skin, a bending body and clothes cut by it.
- A head turns and nods with no second drawing: each face part has a depth and slides across the head
  (`turn`, `nod` in the pose), the near part squashing toward the edge. It is a cheat good for about 40 degrees.
- `examples/mascot-lab/crew.py`: a cat, a rabbit, a dog, a girl, a boy, a frog, a car, a truck and a bus, each a
  spec of a few lines. Clips `crew_act` (six of them, one acting), `crew_talk` (three share a narration and turn
  to the speaker), `crew_go` (two vehicles roll, a cat walks). Pops: none.
- `.claude/skills/make-mascot/SKILL.md` is the procedure from a one-line brief to an acting mascot.
- Where it lives: inside Motion Kit, as two modules, because it stands on `drawn`, `rig` and `lips`. The
  alternative is its own repository (a mascot generator with Motion Kit as a dependency); worth it once the
  presets have their own releases or a page-side runtime. Nothing here blocks that move.
- Not done: a side and a back view (so a profile walk), Capi ported onto `character`, soft shading, a story
  script layer (who is on screen, who says what) on top of `Actor`.

## Round 9: every side, expressions, more cast (owner: "Cars have eyes on the side?", "all sides, expressions", 19 Dec)

- **Every side from one drawing.** `drawn.Art` has surfaces now. `art.surface(name, cx, R, depth)` is a round form
  seen from above as an ellipse; `art.on(part, surface, mode)` says how a part's shapes lie on it: `front` (each
  vertex wraps round by its angle and goes out of sight at the edge), `back` (drawn as seen from behind),
  `outline` (the form itself narrows to its depth), `attach` (rides a point: ears, a snout that stands out in
  profile, a tail that mirrors, feet, shoulders). The pose's `yaw` turns the body, `head_yaw` the head on it.
  It is a cylinder model, not a second drawing: profile and back are plain but hold together.
- **Vehicles are boxes** (`art.box`): shapes drawn as a side, a nose and a tail, each slid and squeezed by the
  yaw. The eyes fill the windscreen, the mouth is the grille, and the rest pose is a three-quarter view.
- **Expressions**: `character.EXPRESSIONS` (neutral, happy, laugh, sad, angry, surprised, scared, sleepy, wink,
  cheeky, worried, shy) and `character.express(ch, name)`; the mouth has a `frown` key and each eye its own blink.
- **More presets**: hair `long`, `curly`, `bun`; ears `big`; muzzle `beak`; more shading on every build (eye
  rim, the head's shadow on the chest, rim lights, soles).
- **The cast is 19**: cat, rabbit, dog, frog, fox, bear, pig, chick, mouse, lion; four children, a grandmother,
  a father; a car, a truck, a bus. `crew.py` writes four sheets per group (standing, sides, faces, poses).
- Clips: `crew_turn`, `crew_faces`, and `crew_talk` / `crew_go` now turn bodies (a walker faces where it walks, a
  vehicle is side on while it drives and turns to the lens as it stops). Pops: none.
- Weak spots: a human profile is flat (no nose or chin line), hands and feet do not change shape with the view,
  a vehicle has no bonnet or roof top so the three-quarter view is two flat faces, and the walk in profile
  still steps on the spot.

## Round 10: a zoo and a standard test (owner: "all the animals in a zoo", "a standard test for every single mascot", 19 Dec)

![Six of the zoo animals built from specs](img/mascot-lab-zoo.jpg)

- **The zoo**: `examples/mascot-lab/zoo.py` holds 26 more animals as specs (elephant, giraffe, zebra, tiger,
  monkey, gorilla, hippo, rhino, panda, koala, kangaroo, penguin, flamingo, crocodile, parrot, toucan, owl, polar
  bear, sloth, seal, turtle, deer, wolf, red panda, ostrich, meerkat). With the crew that is 45 mascots. New preset
  parts they needed: a long neck, a trunk with tusks, a horn, antlers and horns, masks round the eyes or the face,
  a shell, a thick tail, ears, limbs and marks in their own colours. `python examples/mascot-lab/crew.py out/zoo --zoo`
  draws their sheets.
- **The standard test**: `python -m motionkit.mascot_test <cast file>` (a file with `CAST` and `PAL`). One routine
  of 23 seconds for every mascot, and what it checks, is in the module's docstring. `--sheet dir` writes a strip
  of the routine per mascot, `--only a,b` picks some, `--jobs N` runs them side by side.
- **What the test found, fixed in the kit**:
  1. `drawn.act` jumped when a pose began before the last one had settled. It now takes over from where it got to.
  2. `blend` dropped `yaw` when only one pose had it.
  3. A skin shape going out of sight vanished at a threshold. It now sinks into the form.
  4. A long tail beside the body popped out: the curved join filled the whole gap until it was wide enough.
     Tails are `skin='free'` (joined with no filled corner).
  5. The same with a hanging arm: the join is filled only near where the arm meets the body (`drawn._joined`),
     and the gap between arm and body is no longer painted over.
  6. A muzzle, a trunk and a cap's brim faded in the air past the profile. With `vis='side'` they are painted
     only where the skin does not cover them once they have turned away, so they slide behind the head.
  7. "Too fast" is measured against the mascot's own size, so a bus is not failed for being long.

### Round 10b: a snout is a form (owner: "the mouth keeps facing the camera and it vanishes too late")

The muzzle was a flat drawing that slid across the head and thinned: its mouth stayed frontal and it faded late.
Now `scale='round'` makes it a small round form of its own on the skull: its outline narrows to `deep` in profile,
its mouth and nostrils wrap round it (the far half goes out of sight at its edge), the nose rides its tip, a trunk
hangs from the tip, and once turned away it recedes and is painted only where the skin does not cover it. A cap's
brim is the same kind of form. The standard test has a check for it; `examples/mascot-lab/lab.py` clip `snouts`
shows it close up.

### Round 10c: the mouth is deformed, not sliced (owner: "bugs in the mouth shape when they turn")

Close-ups showed the mouth sliced at the snout's edge and gone before the profile, a snout that turned see-through
as it left, and mouths, brows and eye slivers hanging in the air beside heads narrower than their surface. Now a
snout seen from above is a parabola (`Lz = 1.5 * deep * r`): a point `u` across it is seen at
`r*u*cos + Lz*(1-u*u)*sin`, the part past the silhouette point stops there, the outline runs between the two
extremes with its root sunk in the head. Lips without a snout are a low form of the same kind. Everything drawn on
a face is clipped to its snout or to the skin outline. The standard test checks that the mouth keeps a side in
profile and never widens while the head turns away.

### Round 11: the far arm, tusks, muzzle kinds, a garden (owner: "the entire arm ... is appearing on this side")
- **What other tools do in a turn** (read 19 Dec): none of them works a turn out by itself. One turn value drives,
  per part, a slide by depth (Live2D: a warp deformer per face part, keyed at the middle, left and right of
  "Angle X", the far side made narrower; [tutorial](https://docs.live2d.com/en/cubism-editor-tutorials/xy/)), and
  a switch of the paint order made in ONE step while the part is hidden (Rive: draw order rules are hold keys,
  "Draw Order cannot be interpolated"; [docs](https://rive.app/docs/editor/animate-mode/animating-draw-order)).
  Spine does the same with draw order keys and weighted meshes
  ([mesh tips](https://eu.esotericsoftware.com/blog/Mesh-creation-tips-vertex-placement)). Here the angle is known
  for every part, so the switch is computed: a part whose anchor has gone round the far side is clipped to what
  lies outside the body.
- `drawn._near(limb, pose)`: how much an arm is on the lens side, from where its shoulder is on the body's surface.
  `drawn._cover(k)`: the clip for a part on its way behind (outside the body, plus a band inside its edge that
  narrows to nothing). Arms, hands, sleeves, arm shades and snouts use it. `limb(ghost=True)` keeps a limb for
  the poses and draws nothing.
- `presets`: six more muzzle kinds and `snout`; tusks as parts; `back`, `tail='coil'|'sting'`, `feet='none'`,
  `arms=False`, `marks='rings'`, `clothes=('elytra',)`, `accessories=('antennae',)`.
- `examples/mascot-lab/zoo.py`: 36 animals (ten of the garden: snail, ladybird, butterfly, bee, caterpillar, snake,
  ant, worm, grasshopper, dragonfly). Clips `garden`, `garden2`, `arms`.
- Test calibration, said plainly: the profile-mouth limit grows with the snout's depth past 1 (a toucan's long beak
  has a long mouth line from the side).
- `add(near=True)`: a second copy of a part on the back, in front of the body while the back faces the lens (wings,
  a house).
- `on(..., side=dict(top=, bot=, drop=))`: the snout's profile drawing per kind, blended in by the turn.
- Weak: the snake is an upright body on a coil, it does not slither; nothing wraps round a body.

## Round 12: body plans (owner: "They're all humanoids... a real slug, a real bee... an owl, with wings", 19 Dec)

Until this round every animal was the upright build (head, torso, two arms, two feet) with another muzzle and
other paint. Now the body plan is a preset too, and the face kit is unchanged on every plan.

- `rear` in a spec (`presets.REARS`): `slug`, `segments`, `snake`, `abdomen`, `haunch`. The rear is one part behind
  the chest, parented to the root so it does not lean with the chest, attached at the back of the torso with
  `scale='trail'`: its length follows the sine of the turn, so it is full from the side and gone from the front.
  `rear_len` sets how long. A snail's house sits on the rear.
- `yaw` in a spec is the view the mascot rests at (about 44 to 52 for a long body); it is kept in `ch.rest`, so the
  standard poses, talk and travel are played from that view.
- Birds: `arms='wings'` (the same limb, wide at the shoulder, coverts and four tip feathers; every arm pose is a
  wing pose), `feet='talon'`, `tail='feathers'`. Flyers: `feet='dangle'`, the mascot hangs at `ch.hover`.
- Four legs: `rear='haunch'` draws a barrel, a far and a near hind leg, a belly, the marks and the tail.
- `examples/mascot-lab/zoo.py`: 43 mascots. The snail, slugs, caterpillar and snake crawl; the bee, butterfly and
  dragonfly fly; owl, parrot, toucan, flamingo, ostrich and penguin have wings; six four-legged versions (elephant,
  zebra, tiger, hippo, wolf, giraffe) stand beside their upright ones for comparison.
- Test calibration, said plainly: the floor check has a rule for flyers (they must hang, not stand). Nothing else
  in the test was loosened; all 62 mascots pass, pops none on the three body clips.
- A fault found by the pop check: `drawn.act` handed out the plan's own pose; a clip that wrote a yaw into it
  changed the rest pose and the cast spun. `act` returns a copy now.

What Rive's own sample files do (read from the public `.riv` files in Rive's runtime repositories, none of their
art is copied here):
- A head turn in their zombie sample is ONE head outline that never changes; the features slide across it and are
  squashed to a thin sliver at the profile, the layer order is switched at that sliver frame, the ears flip
  through zero width and the back of the head slides the other way. This is what the kit's wrap does.
- A four-legged body in their centaur sample: each leg is a chain of three bones with two IK constraints (the hoof
  stays planted, the hock bends the other way), each leg is one outline bent by its bones, and the far legs and
  the tail have their own layer order. The kit's `haunch` has none of this yet: its hind legs are drawn, not
  rigged, and do not walk.
- Fourteen character files were found in those repositories; none is a bird with wings.

Weak, honestly: the four-legged build is a low barrel behind an upright chest, not a real quadruped (needs the leg
chains above and a head carried forward); from straight behind a long body is hidden by the chest; wings and a
house stay behind a long body from the back; the slug is a wedge; the snake does not slither; the ladybird and
the grasshopper are still upright.

## Round 13: each animal its own drawing (owner: "They all look like having human faces", 19 Dec)

The preset kit puts one face (two eyes with whites, brows, a mouth) on every head, so every animal read as a
person in a costume, whatever body it had. This round starts the designs again, not the engine.

- `examples/mascot-lab/critters.py`: an owl (128 shapes), a bee (87) and a snail (62), each drawn by hand in one
  view with its own anatomy and its own poses. Owl: one neckless mass, heart-shaped facial disc, amber iris eyes
  with no white, a beak whose lower half drops to talk, layered wings that lift at the shoulder, talons, tufts that
  act as brows. Bee: in the air, three-quarter, striped abdomen, fluffy thorax, a head that is mostly two dark eyes,
  elbowed feelers, four beating wings, six legs (the front pair are its hands). Snail: side view, frilled foot, a
  neck that bends as one tube, eyes on stalks that lean and pull in, a spiral house.
- Shared underneath: `Art` parts and keys, the one skin, `bend`, `Critter` (breath, blinks, followers, an `alive`
  hook for what the animal does by itself), `talk` (lip shapes to an opening beak or mouth).
- Lab clips `critters` (acting) and `critters_talk` (one narration, three mouths); pops none.
- Not done: these three have one view each (no turn), no walk or crawl cycle, and they are not on the
  `character` contract or in the standard test yet. Judged from stills and strips only.

## Round 14: the three turn their heads, dance and sing (owner: "a good start, but lots of problems", 19 Dec)

- Faults fixed after a close-up pass: closed eyes were flat discs (now a lid with a dark arc), the owl's lower beak
  came off when it opened, the bee's sting floated behind it, the snail's lids had the wrong colour.
- `critters.turned(pose, k, table)` and `critters.look(name, pose, k)`: the head turn of a one-view drawing, as in
  Rive's sample files: features slide by their depth and squash toward the edge. About 40 degrees each way; there
  is no profile or back view.
- `critters.dance(name, sway, hit, odd)`: a move per body on the same beats. Lab clip `critters_sing`: the goat
  chorus with lip sync, the dance and head turns on the bars; `critters` now has head turns in the acting.
- Not done: walking, flying off or crawling across the stage, a full turn, the standard test for these three.

## Round 15: one piece, a ball for a head (owner: the bee "always facing the camera", feet and stalks "disconnected", 19 Dec)

- Bee: `critters.sphere` turns the round head up to 80 degrees each way and past it (the far eye goes behind);
  mouth and eyes share the rule. The abdomen is now plates with a furry front edge, creases, a pale underside,
  a gloss and a curl (`bend`), not bands on an oval.
- Owl: legs behind the body in the foot parts. Snail: the house is painted before the skin.
- `critters.check`: every pose, look and dance move must paint as one piece. On its first run it found the owl's
  face lines outside the head in a turn and the bee's feelers leaving the head; both fixed.

## Round 16: wider turns and travel (owner: "keep improving all the mechanism", 19 Dec)

- Owl: the facial discs are parts on the ball head (`OWL_HEAD`), so the head swivels 72 degrees each way: the far
  disc goes behind, the beak stands out past the head in profile. Chest feathers are scallops.
- Snail: its mouth and feelers slide round the head end when it turns its face to the lens (`SNAIL_HEAD`).
- `critters.travel(name, u, span)` and the lab clip `critters_go`. `critters.check` now covers travel poses too.
- Still not done: a back view, the standard test for these three, a story layer that strings acting, talk and
  travel from a script. Shapes of the owl's wings and feet and the snail's foot are first drafts.

## Round 17: every direction (owner: "all the characters be able to rotate in all directions", 19 Dec)

- `critters.face`: the owl's whole body turns through 360 degrees from its one drawing. The belly is a part on the
  body ball, each wing rides its side (hidden on the far side), the feet step round, the tail swings out behind,
  the head adds its own turn within `NECK`. The back is plain feathers: nothing is drawn for it yet.
- `critters.around`: the bee and the snail face right or left (the drawing mirrored), the head turning to the lens
  on the way. This is a turn through a narrow frame, not a front view. Rive files do the same with a mirrored
  artboard; a real front or back view of these two needs a second drawing each.
- The snail's stalks, eyes and feelers left the merged skin. `critters.check` covers twelve directions.

## Round 18: animated the way Rive's files are (owner: "You're not studying Rive well enough", 19 Dec)

The study this time was of the animation data, not the drawings. Rive's public character files were played in Rive's
own runtime (`@rive-app/canvas`, low-level API, headless Chromium, stepped frame by frame) and their animations were
read key by key with a parser built on the runtime's generated headers. Eleven loops of seven characters:

| file / animation | channels | parts | a key every | parts take the beat | default curve | squash |
|---|---|---|---|---|---|---|
| spotify_kids_demo / Idle | 24 | 19 | 20 frames | at 11 delays, -10 to +8 frames | 100% | 0.80 to 1.12 |
| spotify_kids_demo / Dance | 26 | 20 | 15 | 11 delays, -7 to +6 | 100% | 0.80 to 1.12 |
| birb / idle | 11 | 8 | 60 | 5 delays | 86% | 0.95 to 1.05 |
| birb / slowDance | 11 | 8 | 30 | 4 delays, 0 to 14 | 56% | 0.95 to 1.05 |
| marty / Animation1 | 27 | 21 | 30 | in step | 88% | 0.93 to 1.00 |
| Bear / Holiday_Loop | 50 | 26 | 13 | 5 delays, -6 to +4 | 86% | 0.77 to 1.08 |
| Zombie_Character / Walk | 18 | 12 | 30 | 4 delays, -11 to +11 | 65% | none on the body |
| centaur / Idle, Walk | 6, 18 | 6, 10 | 30, 16 | 4 and 9 delays | 100%, 79% | none |
| joel_v3 / Idle, Run | 7, 22 | 6, 11 | 30, 10 | 5 delays each | 100%, 78% | run: 0.87 to 1.04 |

What the files do, and what ours did before this round:

- **Pose to pose on many channels.** A key every 13 to 30 frames at 60 fps, on 6 to 50 channels. Our owl standing
  still moved 2 channels (a breath on a sine wave and a blink); its dance moved 20, all on two formulas.
- **One curve.** 56 to 100% of the keys use Rive's default cubic (0.42, 0, 0.58, 1). The others are few and
  specific: a fast-out (0.09, 0.45, 0.32, 1.0), a slow-in into a hit (0.42, 0, 0.83, 0.47), and one that backs away
  first and overshoots (0.17, -0.31, 0.18, 1.03). They are `timeline.CURVES`.
- **Stagger.** The same keys sit on every part, each copy a few frames later: in the Spotify idle the body bobs at
  frames 19, 39, 60, its squash at +2, the head at +5 and +6, the arms at +9 to +13, a hair point at +29. In the
  zombie walk the trunk turns 5 frames after the bob, the far arm 11, the head 19. Ours moved in step.
- **Layers.** Idle and Dance are states of one layer with crossfades of 0.4 and 0.2 s; Blink is a second layer
  playing all the time. joel_v3 has four layers (state, aim as a 1D blend, shoot, hit) with 0.05 to 0.2 s fades.
- **Blinks.** Spotify: shut in 9 frames, held 11, open in 10. Centaur: 5, 9, 6, the eye stretching to 1.3 as it
  shuts and popping to 1.2 wide before a 23-frame settle, and a double blink 28 frames apart. birb: closed 7 frames.
  look.riv blinks as the face starts to turn. Ours: 0.26 s, symmetric, on a fixed period.
- **Looks.** look.riv's idle moves the face to a new place in 25 to 32 frames and holds 0.5 to 1.1 s.
- **A change of feeling.** look.riv "happy": the face goes the wrong way for 16 frames, then up over 32 with the
  fast-out curve; the eyes change at frame 11.
- **Lip sync.** lip-sync.riv is Rive's own rig: 13 to 15 drawn mouth shapes, any-state transitions of 0.2 s, or a
  direct blend with one 0..100 input per shape. Ours had one shape that opened.
- **A head turn** (cat_follow_cursor_demo.riv, read on the owner's machine): the head outline narrows to 0.82 in
  profile, the ears close into one tuft, the face slides further than the head is wide and is cut by the head.

What was built:

- `motionkit/timeline.py`: `Clip` (keys on channels, a curve per key, `swing`, `pose`, `stagger`, loops and
  one-shots), `Show` (layers, crossfades, a beat clock), `blink`, `blink_times`, `glances`, `merge`, and `measure`,
  which reads any pose function in the terms of the table above. `python -m motionkit.timeline` tests it.
- `examples/mascot-lab/critters.py`: `ORDER` (each part's delay), `LIFE` (breath and weight clips), `dance_clip`
  (8 beats, down and squashed on the beat), `GO` and `travel` (a hop, a flight, a crawl as keyed cycles),
  `acted` (a pose change with anticipation, overshoot and stagger), `talk` (open, round, wide), `Critter` on a
  `Show`, `alive_enough`. The owl's tufts turn with its head, its tail shows from behind, the bee's neck is tighter.
- Lab clips: critters_alive (just standing), critters, critters_sing, critters_go, critters_turn, critters_talk.

Ours in the same measure, before and now (channels / parts / different delays):

| | owl | bee | snail |
|---|---|---|---|
| standing, before | 2 / 1 / 1 | 12 / 6 / 2 (wings) | 2 / 1 / 1 |
| standing, now | 19 / 11 / 10 | 27 / 17 / 9 | 16 / 10 / 9 |
| dance, before | 20 / 12 / 3 | 25 / 17 / 2 | 13 / 8 / 1 |
| dance, now | 22 / 13 / 12 | 27 / 17 / 11 | 20 / 10 / 7 |

Not done: the numbers say the motion is built like Rive's, not that it looks as good; nobody has watched it at speed.
The owl's profile was still a face on the rim of a ball and its back had no feather drawing (both redrawn in round
19), and the bee and the snail still turn by mirroring. Rive's long-snouted sample turns its muzzle by keying about 30 outline points per
pose; our presets slide a muzzle form instead. No mascot is on a script layer yet (a story as cues on a `Show`).

## Round 19: the owl from its side, rooted stalks, the bee's layers (owner: "Why does the owl still look boxy?", 19 Dec)

The owner sent a screenshot of the owl in profile: a tall box with straight sides, the beak a small triangle on the
rim, both feet bunched at the front corner. Three causes, all in the drawing, none in the motion:

- **The outlines were rounded rectangles.** Body and head are now cages of eight points with every corner as round
  as its sides allow (`critters._cage`): an egg and a wide dome. They fill 0.82 to 0.84 of their boxes (before 0.89;
  a circle 0.785), and `drawn_right` holds them under 0.84 from every side.
- **A turn only slid the front drawing round a ball.** The owl now has a second drawing of what a turn changes, as
  keys that `face` blends in: the body in profile (deep chest, straighter back down to the rump), the head in
  profile, the beak as a hook seen from the side (it stands 60 units out of the head; open, the lower half drops),
  the toes laid along the ground (two forward, one back). `_sides` builds each pair of keys, facing right and
  facing left, from one side drawing. The pale front slides round and stays as the curve of the chest, the near wing
  leans back along the side, the tail's root stays inside the rump, and from behind rows of feathers lap down the back.
- **The feet were placed on the body's surface.** They are now where the legs are, either side of the body's
  middle, so in profile both stand under it, one a little ahead; the far foot is painted behind the near one.

The snail's stalks started 8 units under the head's top edge and slid sideways with a look, so a lean showed their
cut ends. Their roots are now 35 units inside the head, and each stalk with its eyeball is painted as one outline
with the head in a merge of its own (`a.skin(S, 12, group='stalk_l')`): the corners where it leaves the head are
curves, and the two stalks cannot merge with each other (the owner's earlier remark).

The bee's layers: the abdomen's plates and shade were painted over the thorax (they are clipped to the abdomen, and
the abdomen reaches under the thorax), which read as a see-through wedge. The thorax is now painted again over
them, with a contact shade on the abdomen behind it. The far legs were see-through (alpha 0.6, darker where line
and foot overlapped): now a paler solid colour. The yellow veil of shade over the dark plates made them look
see-through: now a dark veil. The front leg, its hand, is painted after the head, so a wave passes before the face.

Not done: the owl's face in profile is still the near eye on a narrowed disc at the head's edge; the bee and the
snail still turn by mirroring (front and back drawings of each are the same work as the owl's side keys); the owl's
wings do not yet fold over its back from behind.

## Round 20: every animal has a front, a back and everything between (improvement pass, 21 Dec)

The open list of round 19, worked off: the bee and the snail turned by mirroring, the owl's near eye sat on the edge of
its head in profile, and the engine had not been searched for faults since it was written.

**A long animal has a place in space** (`motionkit/turn.py`, `examples/mascot-lab/bee.py`, `snail.py`). Sliding and
squashing a side drawing works on a round owl and breaks on a bee, whose abdomen is BEHIND her when she faces us. Her
body is now a chain of rings and balls in her own space (so far ahead, so far to the side, so high) and its outline is
worked out for the direction she faces: `outline(rings)` is the exact rubber band round them, in curves, so it moves
smoothly. Bands, scallops, fur, marks and faces are still placed by hand, but on those forms, and leave at their edge. The
snail's house is a slab: a full coil from the side, a narrow ribbed dome from the front.

**What is in front changes little by little.** The paint order is fixed (a sorted order flips in one frame and pops). A
layer that has to change sides is in the drawing twice, and the second copy is clipped by `nearer(a, b)`: the part of
the picture where ball b's surface is closer to the lens than ball a's. That clip grows from nothing to everything as
the animal turns, so the abdomen slides over the thorax.

**Directions are numbers until the last step.** A pose carries `yaw` (which way the body faces) and `gaze` (how far
the head turns on it); layers, dances and looks only add to them, and `Critter.pose` works out the drawing once, at the
very end, with the neck's limit applied there. Before, a look and a turn each moved the drawn parts themselves.

**The owl.** The near eye stays at least 24 units inside the head in profile, and an eye comes and goes at the very
edge of the head, never in the middle of a cheek. The far wing goes behind the body (it used to shrink in place). The
back of the head has feather marks. The ear tufts sweep back from the face and stay two in profile: each is merged
with the head in a group of its own, because one merge for both filled the gap between them like a web.

**Seven engine faults** found by reading and probing, each with a self-test where one is possible: the first clip on a
`timeline.Show` layer jumped in at full strength; a change that interrupted a `rig.States` cross-fade jumped; `rig.Follow`
moved before its own start; in the player, picking a clip while another loaded broke the page; a word that starts with a
hyphen hung espeak-ng; silence opened the mouth (`lips.envelope`); a hidden part left what hangs from it in the picture.

**The live page is a third of the size** (`rig.RecordCanvas`, `rig.pack`). A drawn shape mostly moves as a whole, so its
outline is written once and a frame that only moves it says so with a matrix, shared by the whole part; then the file is
squeezed. The turn clip went from 33 MB to 8 MB and all six clips fit on one page. The browser draws
the same picture as the render (two frames of each clip compared), at about 30 ms a frame with no graphics card.

New checks: `critters.every_side` (from every 15 degrees: a body and never a sliver, both eyes from the front, none
from behind, what is at the back in front from behind), `turn.check`, and the recording's own test in `rig.check`.

## Round 21: any number of legs, any number of wings (owner: "layers that should be behind appear in front", 21 Dec)

Owner, on the owl turned away: "we can still see the legs coming to the front... Maybe we need to find a way to make this
work for any kind of anatomy, animal, shape, how many legs, how many wings. It shouldn't matter." And on its turn: the eye on
the side it turns to "will disappear first", and the beak "looks like a growing when it reaches the side view".

**What was wrong.** A drawn animal has one paint order, and a leg does not: it is behind the belly, comes out under it, passes
in front of the leg beside it. Every rule we had chose an order per limb (a layer that fades, a copy that slides in, a
part clipped by one ball), so each new limb was a new special case, and each direction nobody had looked at was a chance to
be wrong. Rive switches the order in one step while a part is hidden; that needs a person who keys every turn.

**One rule: what is nearest is what is seen** (`motionkit/anatomy.py`). A limb is a form in space, not a layer: a soft tube
(leg, arm, tail, neck, feeler, toe, claw), a plate (wing, ear, fin) or a spot on a ball (eye, dot). The body is balls and
eggs, or one more tube. For the pose of the moment the kit works out, point by point on a fine grid, where a limb is
nearer to the lens than the body and than the limbs it crosses. The limb is painted whole behind, and once more in front inside
exactly that region. There is no order to choose and no moment when it flips, so nothing pops: a region grows from nothing.
Limbs grow out of limbs (toes with claws on a leg, a jaw on a head), each by the same rule. The idea is known as local layering
(McCann and Pollard, see docs/MASCOT-RESEARCH.md): the order belongs to each overlap, not to the whole drawing.

**The owl and the bee are on it.** The owl keeps its hand-placed body; its legs (thigh, shank, toes, claws), its three tail
feathers and its beak (upper, lower, mouth, tongue) are limbs, and its flat wings go behind the body only where
the body is nearer (`Anatomy.over`). The beak is one form in space, so it has one size: its length seen from the side is what
points at us from the front. The near eye is never wider than from the front, the far one narrows and leaves last, at the edge
of the head. The bee's six legs and four wings are limbs on her thorax. The snail was looked at from 12 sides and needed none.

**A whole animal can be grown** (`anatomy.grown`, `examples/mascot-lab/beasts.py`): a flamingo (two legs), a fox (four), a
dragon (four and two wings), a ladybird (six), a spider (eight), an octopus (eight arms), a centipede (twenty). Each is 20 to 40
lines that only say where its forms are; `gait` and `step` walk any number of legs. They turn, walk and blink from the start.
They are the proof of the rule, plainer than the hand-drawn three, and not finished characters.

**Checked, not trusted.** `anatomy.wrong_layers` paints an animal with every limb in a flat colour of its own and compares each
point with what is really nearest there. `critters.py --check` runs it on the owl and the bee from every 20 degrees, in every
pose, dancing and travelling; `beasts.py --check` on the seven from every 30 degrees; `python -m motionkit.anatomy` on
animals made at random. It found faults no one had seen (a toe over its own claw, a neck over a wing).

**Recording.** `lab.py` shares a clip's frames over all the cores (`rig.join`), makes the MP4 from the page's own recording
(`rig.play`, so both show the same), and checks for pops in it on the way (`--pops --page`). Outlines are written as steps from
point to point: about 40% smaller. The player has one sound for the whole page, so none can be left playing.

What it costs: the owl takes about 0.3 s a frame to draw (0.02 s before), because regions are worked out for every limb. The
page plays recordings and is not slower.

## Round 22: told what to do by name, and soft shading (25 Dec)

The two ideas taken from the AI mascot service above, built for the owl, the bee and the snail.

- **A repertoire** (`timeline.Repertoire`): a character's short list of what it can be told to do. Actions are one-shot
  clips that start and end at rest (`timeline.act_clip` acts any pose: the face first, a small backing away, a touch
  past the pose, a hold, home; each part a few frames after the part it hangs on). States are loops that are on
  between two times (`timeline.held` holds a pose). A new action crossfades from the one before in 0.15 s, as Rive's
  any-state transition does. Life (breath, weight, looks, blinks) keeps playing under both.

      c = critters.Critter('owl')
      c.can()                                    # {'actions': ['glad', 'hoot', 'hop', ...], 'states': ['asleep', 'dance', 'talk']}
      c.do('wave', T.at('hello'))                # an action on a word
      c.do('dance', T.bar_near(8.0), until=16.0) # a state from a bar to a time

  `Repertoire.check()` finds an action that does not come home and a step that pops (far bigger than the steps
  either side of it); `critters.py --check` runs it for all three. Clip: `lab.py --only critters_cues`.
- **Soft shading**: `Canvas.soft` fills a shape whose edge fades over a number of pixels (copies of it grown and
  shrunk, each a little clear; about 3 px a step so no ring shows). `Art.add(..., soft=)` and `Art.soften(colours, by)`
  give a drawing's shades soft edges (a mark smaller than four feathers stays sharp). `Art.form` rounds the whole
  body: a soft shade on the side it points to and, called again, a soft light on the other, worked out each frame from
  the outline drawn, so it follows every pose and turn. `of=`/`after=` round a part painted again later (the owl's
  head). `critters.SOFT` and `soft_look` set it for the three.
- Lesson: an action played in place from a travel cycle runs at the cycle's own speed, which a crossing stretched; the
  owl's hop seen from the front popped at 30 fps until it was played 1.8 times slower with its wings opening less.
- Costs: the soft layers make a recorded page about twice as big (17 s of the three: 31 MB).

## Round 23: a troupe of seven (owner: "explore other animals, other mascots... little monsters, little humans, tall humans", 25 Dec)

The owner found the acting of round 22 right and asked for a wide variety of characters. Hand-drawing each the way the owl
was drawn costs days a character, so the seven are grown whole (`anatomy.grown`, as the beasts of round 21) and then
dressed by hand on those forms (`examples/mascot-lab/troupe.py`): Gloop, a one-eyed little monster with horns; Bramble, a tall
shaggy monster with curled horns and fangs; Wisp, a ghost with no legs; Nina, a small child with two puffs of hair; Otto, a
tall man with a beard, round glasses and a beanie; Mimi, a cat on four legs; Tux, a penguin with a scarf.

- **One acting contract for every body.** A pose is the kit's channels (`body`, `head`, `arm_l`, `arm_r`, `feet`, `keys`),
  so one repertoire serves all seven: actions wave, hop, cheer, surprised, shrug, sad, cross, laugh; states talk, dance,
  walk, asleep. Each body reads them its own way: the cat lifts a front paw for an arm, the penguin swings a flipper, the
  ghost floats up for a hop and its tail trails. `troupe.Member(name).do('wave', t)`, as `critters.Critter`.
- **Faces drawn on the balls** (`eye`, `brow`, `mouth`, `cheek`): an eye closes by squashing toward its lower lid and
  becomes a curved line, down for a blink, up for a laugh (a lid painted over the white left a pale ring at its edge).
  A brow's inner end is lifted at rest, drops when cross, rises when sad, for either eye. A mouth opens, smiles, rounds,
  and can carry teeth or fangs.
- **Soft shading on grown limbs**: `Tube(soft=)` paints its shade and its light with feathered edges (the shade region is
  filled soft, kept inside the limb). Live ops may now carry `('soft', units)` where a stroke width goes.
- **`anatomy.swing` turns Plates too** (eyes, brows, mouths on a head), so a head turns, nods and tips on its neck with
  everything drawn on it.
- **Legs take their length from the hip height**, a touch longer than the drop, so every body stands with soft knees
  instead of a squat (the first sheets showed all seven crouching).
- Checks: `troupe.py --check` (every part painted where it is nearest from every 30 degrees, standing, walking and in
  each action; every action comes home); `lab.py --pops` on the clips `troupe` and `troupe_turn`.
- Still weak: plainer than the hand-drawn owl (the price of growing); not watched at speed; the cat's white socks have a
  soft rim; Otto's arms can reach a neighbour in a tight row.
- Owner on the first preview: "limbs look disconnected from body"; "some mascots are composed of very simple shapes, need
  more detail"; the pink cheeks are "too much... do we really need that". Answers: `shoulders()` (a round yoke the arms grow
  out of, roots inside it) on the two people; detail on all seven with `strokes` (fur, stripes, stitches, toes drawn on a
  ball) and `tuft` (a pointed lock), plus claws, laces and soles through `legs(dress=)`, a collar and bell, a backpack, a
  striped scarf, a crest; blush is now an expression (`keys.blush`), shown in laugh, cheer and the new `shy`, never at rest.
- Rule: a limb's root sits inside a mass of the body (a shoulder, a hip); a limb that starts beside the body reads as stuck on.
- The live page shows how much of a clip has loaded; `LAB_FPS=24` records a lighter page; a clip over the host's 32 MiB
  file cap is cut by `rig.pack_parts` into NAME.json, NAME.2.json... and joined by the page.

## How good it is (honest)

- Checked as stills and strips, frame by frame for pops, with the numeric self-tests, and the page plays in a headless
  browser. The one who made it cannot watch it at speed or hear it: rhythm and charm are for a person to judge.
- espeak-ng reads English by sound ("goat" is g-oh-oo-t, letters said g-o-a-t) and Portuguese by its rules
  (ão, nh, lh, ç, r). It is the biggest single improvement over the letters.
- Rhubarb is the most faithful on a dry voice (it hears what was actually said) but needs the binary, is English
  first (other languages use its phonetic recogniser) and is poor on a full song mix. For songs, use a vocal stem.
- Loudness from a full mix is rough (the band opens the jaw on drums). With a vocal stem it is clean.
- A mouth may snap open over two frames (like hand-drawn lip sync); `lips.MAX_STEP` checks it never pops in one.
- The owl, the bee and the snail turn all the way round, but each is still placed by hand, shape by shape. The forms in
  space make the turn cheap, not the design.

## What an AI mascot service puts in its Rive files (studied 25 Dec)

Move (frommove.com) makes a mascot from a sentence or a picture and sells it as a `.riv` file, an MP4 or a GIF. Its own
site plays the `.riv` files it publishes. Those were read with the same parser as Rive's samples and played in
`@rive-app/canvas` 2.x (high level, `autoBind: true`, headless Chromium). Numbers only; none of their art or code is here.

- **One drawn view, soft shading.** 100 to 360 shapes per character, 10 to 220 bones, and shade drawn as blurred
  (feathered) shapes, not as flat darker ones. A character turns only a little: three-quarters when it walks, its
  back during a spin jump. The look comes from the drawing and the shading, as it did in Rive's own files.
- **A short list of named actions.** Each character has a view model with a few states (walking, talking,
  listening) and triggers (wave, celebrate, laugh, get scared, love, poke). An app or a timeline sets the state
  or fires a trigger, and that is all it controls.
- **Life in a script, acts in keys.** Each file carries a compiled Luau script (Rive Scripting) that runs all the
  time: springs, a look that follows a target, blinks, small random changes. The acts are keyed animations on bones.
  The cast on the site's stage is drawn entirely by scripts: one for limbs drawn as paths, one for joints that
  reach (IK), one for a hand that grips, a large one for acting.
- **What it costs us nothing to take:** the same split for our mascots, `life` (always on, procedural) under `acts`
  (keyed, fired by name on the film's clock with `T.at`), with a short action list per character; and soft
  shading (a blurred shade shape clipped to the body) instead of a flat darker one.

## Next steps (each can be its own thread)

1. **Watch the preview at speed with sound**, then fix what the eye finds (mouth timing, ear springiness).
   Then a script layer for stories: who enters, faces whom, says what, on one clock.
2. **A kids-song test**: a short original children's song with a separate vocal stem (Suno stems), one mascot
   singing and dancing, to judge lip sync on singing for real. Needs a destination decided.
3. **More hand-drawn animals**, once the three are approved. Start by growing it whole (`motionkit.anatomy`, as in
   `beasts.py`): it stands, turns and walks at once. Then draw over its body by hand what makes it a character.
4. **Interactive runtime**: a small JS port of `rig` (bones, skin, springs, states) so a page can react to
   clicks and live audio like a `.riv` file. Today the page plays baked frames.
5. **Rive import/export** is not worth it: `.riv` is a binary editor format; drawing in code keeps everything in
   one place. Lottie export of baked frames is possible if a client needs it.

## Tools and licences

- espeak-ng (GPL-3, run as a separate program, not linked): `apt install espeak-ng`, `brew install espeak-ng`.
  Without it the kit falls back to letters.
- Rhubarb Lip Sync (MIT): a release binary from github.com/DanielSWolf/rhubarb-lip-sync; point `RHUBARB` at it.
- No paid service is used. Both are optional add-ons to the free path.
