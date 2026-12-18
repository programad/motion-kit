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

## How good it is (honest)

- Checked as stills (contact strips), with the numeric self-tests, and the page loads and plays in a headless
  browser. Nobody has watched it at speed with sound yet.
- espeak-ng reads English by sound ("goat" is g-oh-oo-t, letters said g-o-a-t) and Portuguese by its rules
  (ão, nh, lh, ç, r). It is the biggest single improvement over the letters.
- Rhubarb is the most faithful on a dry voice (it hears what was actually said) but needs the binary, is English
  first (other languages use its phonetic recogniser) and is poor on a full song mix. For songs, use a vocal stem.
- Loudness from a full mix is rough (the band opens the jaw on drums). With a vocal stem it is clean.
- A mouth may snap open over two frames (like hand-drawn lip sync); `lips.MAX_STEP` checks it never pops in one.
- The mascot is one design. The rig is general, but the face, arms and ears are drawn in the lab's `cast.py`.

## Next steps (each can be its own thread)

1. **Watch the preview at speed with sound**, then fix what the eye finds (mouth timing, ear springiness).
2. **A kids-song test**: a short original children's song with a separate vocal stem (Suno stems), one mascot
   singing and dancing, to judge lip sync on singing for real. Needs a destination decided.
3. **Rig more mascots from one file**: move the face, mouth and limb drawing out of the lab into the kit
   (`rig.mascot` or `mascots.py` on the rig), so a new mascot is a new outline and colours, not new code; let
   the existing `mascots.mascot` shapes use skinned bodies.
4. **Interactive runtime**: a small JS port of `rig` (bones, skin, springs, states) so a page can react to
   clicks and live audio like a `.riv` file. Today the page plays baked frames.
5. **Rive import/export** is not worth it: `.riv` is a binary editor format; drawing in code keeps everything in
   one place. Lottie export of baked frames is possible if a client needs it.

## Tools and licences

- espeak-ng (GPL-3, run as a separate program, not linked): `apt install espeak-ng`, `brew install espeak-ng`.
  Without it the kit falls back to letters.
- Rhubarb Lip Sync (MIT): a release binary from github.com/DanielSWolf/rhubarb-lip-sync; point `RHUBARB` at it.
- No paid service is used. Both are optional add-ons to the free path.
