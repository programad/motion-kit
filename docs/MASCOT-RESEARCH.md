# How Rive, Spine and others animate mascots (research, 19 Dec 2026)

The owner asked for deep research on how Rive, Spine and other tools animate mascots properly, after these bugs in
the drawn mascots (`motionkit/drawn.py`): the far arm drawn on the camera side when a mascot turns, the far arm's
shadow on the near side, muzzles and mouths that stay frontal and vanish late, tusks that vanish as an elephant
turns, parts that look disconnected. This page is what the tools do, with sources, and what it means here.
Web research only (docs, runtime source, papers, forum posts where marked); nothing was copied from any tool.

## The one finding

**No tool sorts a turning character automatically, and none fades a part out by its own geometry.** Every tool
drives a turn from **one angle value** that looks up, per part and per group:

1. a **stepped draw order** (never blended, switched at a chosen angle, while the part is hidden),
2. **stepped drawing swaps** (front / three-quarter / profile mouth, muzzle, tusk),
3. **blended deformation** (features slide by depth, the silhouette moves least).

Our `drawn.Art` paints in the fixed order of `add`, and decides visibility from each shape's own wrap. That is the
root of the far-arm, shadow, mouth and tusk bugs.

## Rive (docs and `rive-runtime` source read)

- **Draw order** is the hierarchy order unless a **Draw Rule** pulls a drawable (or a whole group) above or below a
  named target shape. Each frame, `Artboard::sortDrawOrder` (src/artboard.cpp) moves drawables with an active
  target into that target's list and splices it before or after the target. The active target can be set by
  index, so **one number switches a whole block**. Draw-order keys are **hold keys**: "Draw Order cannot be
  interpolated". rive.app/docs/editor/animate-mode/animating-draw-order, github.com/rive-app/rive-runtime
  (src/draw_rules.cpp, src/artboard.cpp).
- **Solos** show exactly one child of a group, switched instantly and keyable. Used to switch views of a rig (a
  front muzzle, a 3/4 muzzle, a profile muzzle). rive.app/docs/editor/manipulating-shapes/solos
- **Skinning**: vertices and Bezier handles weighted to up to 4 bones, linear blend skinning
  (src/bones/weight.cpp, skin.cpp). One outline bends across shoulder and elbow: no seams.
- **Constraints**: IK (bend direction flip, strength blends FK/IK), distance (keep features within the face),
  translation/rotation/scale with strength and clamps.
- **Head turns are hand-posed timelines** scrubbed by a **joystick** or a 1D **blend state** over front / 3/4 / side.
  Parallax: parts in front (hair, glasses, snout) move more than the face, held on the face by a distance
  constraint (rive.app/blog/animated-avatars, seen in excerpts only).
- **State machine layers** run together (body, mouth, blink); additive blends stack expressions.
- **Duolingo** (blog.duolingo.com/world-character-visemes, rive.app/blog/duolingo-s-ai-powered-video-call-brings-lily-to-life):
  20+ mouth shapes per character, each phoneme mapped to a viseme from speech timing, mouth states run beside
  body states; Lily is head and body as nested artboards, 8 x 8 idles, under 1 MB.

## Spine (user guide, examples and `spine-runtimes` source read)

- **Draw order is a list of slots**, keyable. `DrawOrderTimeline.apply` (spine-ts 4.2 Animation.ts) replaces the
  whole order at a key and never reads alpha: **a step, never a blend**. esotericsoftware.com/spine-slots,
  esotericsoftware.com/blog/keyable-draw-order
- **When to switch**: "when the new side that should come to the front is about to be revealed"
  (esotericsoftware.com/blog/Rotating-diamond-tutorial). The swap happens while the part is hidden.
- **Spine 4.3**: draw-order **folders** reorder one group (arm and its shading) without the rest; **sliders**
  map one bone value to a frame of a turn animation, and "drive draw order so the arms pass naturally in front of
  and behind the body" and swap mouth images (en.esotericsoftware.com/blog/Spine-4.3-released).
- **Turnarounds**: one template turn animation (attachments swapped by stepped keys, null hides a part); swapping
  face images makes features "snap" unless the swap is hidden (forum, snippets only).
- **The owl head turn** (esotericsoftware.com/spine-examples-owl): bones `head`, `control`, `control-back`; a
  transform constraint makes `control-back` follow `control` at **-100 %** (the back of the head slides the other
  way). The head mesh is in rings: the middle weighted to `control`, the rim to `control-back`, the silhouette
  moves least. Eyes are weighted head + control, pupils fully on control, the beak like the eyes. Mix-and-match:
  eyes and hair follow the control at about 20 % (parallax and drag).
- **IK softness** slows the bones as the limb straightens (no snap at full reach); **physics constraints** lag
  hair, ears and cloth (inertia, damping, deterministic mode); clipping attachments mask a run of slots.

## Live2D, Moho, Toon Boom, Character Animator, games

- **Live2D Cubism**: Angle X/Y drive one **warp deformer per feature** (contour, each eye, nose, mouth, each ear);
  features shift toward the turn, the far side squeezes, diagonals blend on a 2D grid of keys
  (docs.live2d.com/en/cubism-editor-tutorials/xy). The 3D rotation tool gives each point a **Z before rotating**
  (docs.live2d.com/en/cubism-editor-manual/apply-3d-rotation-expression). Draw order is keyed to a parameter inside
  **draw-order groups** (docs.live2d.com/en/cubism-editor-manual/drawing-order-group). Inochi2D is the open
  equivalent.
- **Moho**: a Smart Bone morphs the head from front to 3/4; the mouth sits in a switch layer per view, teeth and
  tongue slide inside it; layer sorting by depth breaks across groups, so **one sorting authority per group**
  (Lost Marble forum, not the manual).
- **Toon Boom Harmony**: a grid of head drawings per direction and a copy per mouth pose, one Master Controller
  drives both, so the mouth set always matches the view (Harmony 17 release notes).
- **Character Animator**: Head Turner hard-switches tagged views (front, quarter, profile); each view holds its own
  mouth and eyes (community threads only). After Effects: Joysticks 'n Sliders blend extreme poses; RubberHose
  "Autoflop" flips a limb's bend at a threshold.
- **Games**: project a 3D skeleton, keep its z, draw parts by depth; the shadow is the same skeleton drawn again,
  offset and darkened (remvst.substack.com/p/creating-fake-3d-characters-in-a).

## Papers and open source

- **Rivers, Igarashi, Durand, "2.5D Cartoon Models", SIGGRAPH 2010**
  (www-ui.is.s.u-tokyo.ac.jp/~takeo/papers/alec_siggraph2010_cartoon.pdf): a stroke's **shape** is interpolated
  between drawn key views; its **position and z-order** come from **one 3D anchor point** that rotates. Strokes
  that belong together (pupil and eye) share one anchor so they never drift apart. A few explicit rules: "A above B
  for this range of views", "visible for this range" (the mouth pops from a frontal to a profile drawing), mouth not
  mirrored. Popping happens when two outlines overlap at the moment their order changes: avoid overlap at the
  switch angle. Hair wrapping the head is their stated failure.
- **Meta AnimatedDrawings** (github.com/facebookresearch/AnimatedDrawings, examples/config/README.md): body-part
  groups, each with a depth from chosen joints, drawn sorted by depth; per-limb projection plane.
- **Smith, He, Ye, "Animating Childlike Drawings with 2.5D Character Rigs", 2025** (arxiv.org/html/2502.17866v1):
  sort joints by depth, draw attached parts far to near; facing away, left and right limbs swap; `hide-on-back`
  and `enclosed` (clip to parent) flags; eyes and mouth slide between per-view positions.
- **McCann and Pollard, "Local Layering", SIGGRAPH 2009**: order per overlap region, not one list (a snake coiling
  over itself, a tail round the body).
- **DrawingSpinUp, SIGGRAPH Asia 2024**: contours depend on the view; remove them and redraw after the turn.

## Rive files taken apart (owner: "find Rive files on the internet to explore and learn")

Fourteen sample files from Rive's own public repositories (rive-runtime test assets, rive-ios, rive-android,
rive-flutter, rive-react, rive-wasm, rive-unity-examples) were played in Rive's official web runtime
(`@rive-app/canvas`, frames captured headless) and read object by object with `tools/rive_anatomy.py` (type tables
from rive-runtime's generated headers). Downloaded to a scratch folder for study and deleted; none is in this repo.
No owl or bird in vector exists among them (`birb.riv` is pictures of a 3D render, `bird.riv` is an old format).

**A full 360-degree head turn (`zombie_skins.riv`, artboard `Head_animation`, animation `Rot_1`).** One round
skull outline that never changes; 120 frames for a whole turn; driven by a number input (`numRot3D`) through a 1D
blend. Everything else is 2D transforms of the features, keyed by hand:

| part | what is keyed over the turn (front 60, profile 90, back 120, other profile 150) |
|---|---|
| eyes, mouth | x slides 0, +55, -55, 0; **scaleX 1, 0.02 at each profile**, so the face is squashed to a sliver at the silhouette edge |
| face draw rule | a stepped switch to "behind the head colour" at frame 90 and back at 150: **exactly when the face is a sliver** |
| ears | x -64 to +64 and **scaleX 1 to -1** (the ear mirrors through zero as it passes the profile); draw rule switched at frames 66 and 114 |
| hair tufts | x swings +-45 with a rotation; draw rule switched at the back (frame 120) |
| back of the head | x moves the opposite way (0, -55, +57) and squashes to 0.08: the far side slides against the face |
| shading | the fill colour is keyed light to dark as a side turns away; a trimmed outline stroke slides round the rim |
| shadow | a rotation constraint ties it to the head |

So the "3D" turn is: features on x = R sin(turn), scaleX = cos(turn), the far side moving the other way, mirror
flips through zero, and a stepped draw-order switch at the frame where the part is a sliver. No mesh, no 3D.

**A four-legged body (`centaur_v2.riv`, artboard `Character`).** A horse body with a person's torso, drawn side-on:
- every leg is a chain of 3 bones from the hip (thigh, shin, cannon) with **two IK constraints**: one plants the
  hoof on its target, the second (one parent bone, `invertDirection`) bends the hock the other way, the zigzag of a
  real animal leg. 16 IK constraints in the file, 17 root bones, 16 skins: each leg is one outline bent by its bones.
- far legs and the tail have their own **draw rules** (placed after a named shape), clipping shapes cut the joins.
- the torso is a bone chain (belly, chest, head); the head follows the bow at 50 % (rotation constraint), the jaw
  is two bones, the mouth follows the jaw at 130 % (translation constraint) for a little overshoot.

**Others.** The holiday bear: 65 shapes, 17 clipping shapes (the hands are clip sources so paws hold the gift),
draw rules on the arms. The kids-app monster: 6 joysticks (squash and stretch, two arms, hair, blink) blend
timelines. The avatars: transform and distance constraints keep the face parts on the face.

**What this adds for the kit.** (1) The face turn above is a recipe we can copy exactly: x by sin, scaleX by cos to
a sliver, far side opposite, mirror flip, stepped order switch at the sliver, colour keys for the shade side.
(2) Animal bodies are bone chains per limb with two-stage IK (plant, then bend the other way) and one skinned
outline per limb; a body plan is the list of chains (two legs, four legs, six legs, none), not one humanoid kit.
(3) Draw rules live on each far limb and tail, switched by the angle.

## Rive files, round two: turns measured frame by frame (owner: "you're not studying Rive well enough")

Rive's 17 public repositories hold 1,184 `.riv` files. 24 of them are characters; they were drawn at exact frames
with the official runtime (`@rive-app/canvas`, low-level API: one artboard instance per frame, an animation advanced
to a time and applied, or a named node moved), and read with `tools/rive_anatomy.py`. Study only; none is in this repo.

**A cat that turns its head 180 degrees to follow a point (`cat_follow_cursor_demo.riv`).** The head is driven by a
two-axis joystick (a Horizontal and a Vertical timeline, blended by where the look target is). Horizontal has three
key poses: left profile (frame 0), front (30), right profile (60). What is keyed between them:

| part | left profile | front | right profile |
|---|---|---|---|
| head outline (and its clipping shape) | scaleX 0.82 | 1.0 | 0.82 |
| face group (eyes, nose, mouth together) | x -131, scaleX 0.35 | 0, 1.0 | x +133, scaleX 0.35 |
| mouth on its own | scaleX 0.43 | 1.0 | 0.43 |
| far eye | scaleX 0.01, at the rim | 1.0 | (mirrored) |
| ears | x +13 (both near the middle) | x +-85 (apart) | x +13 |
| pupils | x -1 | 0 | +1 |

- **Everything on the face is clipped by the head outline** (a clipping shape that is the head itself, scaled with
  it). The face slides 131 px, further than the head is wide, so the mouth and nose leave by passing the rim and
  being cut off. Captured frames: the mouth is gone at about 65 % of the way to profile; the near eye ends sitting ON
  the rim, half cut, which reads as a bulging eye in profile. Nothing on the face is ever drawn outside the head.
- The head narrows to 82 % at profile and the two ears close together into one tuft: the silhouette itself turns.
- The four legs: each a three-bone chain with two IK constraints (as the centaur); the far legs carry a draw rule
  that puts them below the body.

**A head that turns its muzzle (`coyote.riv`, a fan drawing; mechanism only).** Same joystick blend, but the muzzle
is not a separate part that slides: about 30 points of the head and muzzle outline are keyed per pose (the snout
tip's x goes 37 at one side to 158 at the other), so the muzzle swings out past the head on the side it points to
and the far cheek shrinks. The eyes slide and narrow (scaleX 0.75 to 0.86 at the sides).

**Neck limits.** Rive's rotation, translation and scale constraints carry a clamp: `min`/`max` switches with
`minValue`/`maxValue` (property keys 190-191, 183-184). In the samples: a rider's part clamped to +-0.44 rad (25
degrees), a robot's feet clamped flat. A head that must not look back into its own body is a clamped rotation.

**Antennae, ears and stalks are separate parts.** In every sample the ears, antennae and tails are their own shapes
moved by nodes or constraints (the cat's ears follow a node at strength -0.5, the opposite way); only the body and
legs are skinned outlines. No sample merges a thin feeler into the body outline.

**Our three critters drawn the same way (critters.py at origin 6f9e781, every 15 degrees).** Defects found:
- Bee and snail: `around` turns the body by squashing the whole drawing in x, so at yaw 0 (facing the lens) and 180
  each is a paper-thin card, and every other angle is the same side view or its mirror. There is no front or back
  view, so the bee "always faces the camera" in three-quarter. Rive's answer is the cat's: turn the head and body by
  keyed poses (front, profile, back), with parts sliding and narrowing inside a clipping outline, never a card flip.
- Bee head: `look` with k below -0.35 is clamped at -28 degrees, but that turn slides the eyes toward the thorax: the
  face turns into her own body. A side-drawn bee's head should only turn toward the lens (0 to +90), never back.
- Owl: its outline is the same at every yaw (profile as wide as the front; ear tufts stay at both corners); the cat
  narrows to 82 % and brings the ears together. The tail shows beside the body in front views (0 to 60, 300 to 345)
  and is hidden in the back view (180), where it should be most visible: its draw order does not flip with yaw.
- Owl face parts are not clipped by the head outline: they hide by scale only, so they vanish late; the cat clips.

## What it means here, per bug (ranked)

1. **Far arm on the camera side.** Give each limb a depth anchor: z = r cos(yaw + slot angle) from its shoulder on
   the body surface. Each limb has two slots, behind the body and in front of it, and its group (arm, hand, sleeve,
   held prop, its shadow) moves as one block. The slot is chosen by the sign of z, **stepped**, switched only while
   the arm is inside the body's silhouette, with a small hysteresis band. Sorting is local to the torso group.
   A test: at the switch angle the arm's outline must not overlap the body's outline outside the body.
2. **Far arm's shadow on the near side.** The shadow belongs to the arm's group (moves with it) and is clipped to
   the surface it falls on and to that surface's near side; a far limb's shadow is never drawn on the near side.
3. **Muzzle and mouth frontal, vanishing late.** Feature depth weights (Spine owl, Live2D Z): the snout tip moves
   most with the turn, the silhouette least, the back of the head the opposite way. Plus **stepped view swaps**:
   a frontal, a 3/4 and a profile mouth/muzzle drawing per species, switched at chosen angles (about 35 and 65
   degrees) while hidden or at matching shapes, never one frontal shape sliding off the edge.
4. **Tusks vanishing.** Tusks, horns and beaks get a Z offset outside the surface (they stick out, not lie on it)
   and their own anchor in the sort; no visibility cut-off, only an order rule ("far tusk behind the trunk past
   x degrees").
5. **Parts disconnected.** Skin one outline across the joints (Rive, Spine weights), keep features inside the head
   with a distance clamp, draw outlines from the merged silhouette, lag loose parts (ears, tails, antennae) with a
   deterministic physics follow.
6. **New creatures.** Snakes and tails wrapping the body need per-overlap order (Local Layering). Ears and
   antennae can be billboards (always face the lens) that still sort through their parent (Rivers).

## Not confirmed

The full Rive "Animated avatars" post; any official Rive or Spine turnaround tutorial; Spine forum threads (read
as search snippets only); whether Live2D interpolates draw order; Moho and Character Animator manuals (forum
sources); AnimatedDrawings' sort direction; how Hollow Knight or Cuphead handle turns; any published source for
yaw-sort hysteresis (standard practice, not sourced).
