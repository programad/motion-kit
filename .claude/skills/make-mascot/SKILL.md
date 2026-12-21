---
name: make-mascot
description: Make an animated mascot or character for a kids' story or an educational song (any animal, child, person or vehicle) from a one-line brief, with Motion Kit's preset parts, so it talks, sings, blinks, turns its head, wears clothes and acts the standard poses without new rig code. Use when someone asks for a mascot, a character, a cast for a story, or a vehicle with a face.
---

# Make a mascot

A mascot here is a **spec**, not a drawing job: a short dict that picks a preset for every part of the body.
`motionkit.presets` builds the drawing (100 or more shapes), `motionkit.character` gives every build the same
contract, so the same acting, lip sync and travel move any of them. If the kit is not set up yet, do step 0 of
`../make-video/SKILL.md` first (clone, `.venv`, packages). Then read `docs/RULES.md` (Characters).
The worked example is `examples/mascot-lab/crew.py` (six mascots and three vehicles) and its clips in
`examples/mascot-lab/lab.py` (`crew_act`, `crew_talk`, `crew_go`).

## 1. From the brief to a spec

Ask at most one question (who is it for and what does it do in the story), then decide the rest yourself:

1. **What it is** decides the silhouette. Pick the three parts that make it that thing and exaggerate them (a
   rabbit is its ears and teeth, a frog is its wide head and eye mounds, a child is hair and clothes). Original
   designs only: nothing that resembles an existing mascot.
2. **Pick a preset per part** (`python -c "from motionkit import presets as p; print(p.HEADS, p.BODIES, p.EARS,
   p.MUZZLES, p.NOSES, p.HAIR, p.FEET, p.TAILS, p.MARKS, p.CLOTHES, p.ACCESSORIES, p.BACKS, p.VEHICLES)"`). Every field
   and its default is in `presets.DEFAULT` (a walker) and `presets.VEHICLE` (a roller).
   The muzzle is the animal: `pointed` (fox, wolf), `wide` (hippo), `long` (crocodile), `disc` (pig), `bill`
   (duck), `hook` (parrot, owl), `beak`, `trunk`, `slab`, `round`; `snout` (about 0.6 to 2.2) is how far it stands
   out. A small animal uses `back='wings' | 'beewings' | 'house'`, `accessories=('antennae',)`, `marks='rings'`,
   `clothes=('elytra',)` (a ladybird), `tail='coil'` with `arms=False, feet='none'` (a snake, a snail, a worm).
   Pick the body plan before the parts (`p.REARS`): an upright walker needs nothing; a crawler is
   `rear='slug' | 'segments' | 'snake'` with `arms=False, feet='none'`; a flyer is `rear='abdomen', feet='dangle'`;
   four legs is `rear='haunch', arms=False`; a bird is `arms='wings', feet='talon', tail='feathers'`. A mascot with
   a `rear` also gets `yaw` (about 44 to 52), the three-quarter view it rests at, and `rear_len` for its length.
3. **Proportions**: head 1.2 to 1.6 times the body's width, eyes large and uneven (`uneven` about 1.15), low on
   the head for a young look. Children get `legs`, shoes, `hands='fingers'`, `muzzle='none'`, `nose='human'`.
4. **Colours** are names in the film's `brand.json` (never a hex code in code): `skin`, `skin2` (belly and
   muzzle), `hair`, `cloth`, `cloth2`, `accent`, `shoe`, `nose`, `ear_in`. Shades and lights are derived.
5. A vehicle is `presets.vehicle(dict(kind='car' | 'truck' | 'bus', ...), pal)`: the face is on the cabin, the
   wheels turn by the distance covered, the body rocks.

```python
from motionkit import presets, character
ch = presets.build(dict(name='Tobi', head='egg', ears='long', muzzle='round', nose='button', teeth='buck',
                        body='pear', tail='stub', hair='tuft', marks='spots', clothes=('vest',),
                        colors=dict(skin='tobi_fur', skin2='tobi_light', nose='tobi_nose', cloth='tobi_cloth')), PAL)
```

## 2. Check it before anyone sees it

1. `character.audit(ch)` must return an empty list (100 shapes or more, the standard parts and keys, one skin, a
   body that bends, uneven eyes, hands that reach in every standard pose). Fix the spec, never the audit.
2. Run the standard test: `python -m motionkit.mascot_test <your cast file> --sheet out/test` (the file has
   `CAST = {name: Character}` and `PAL`). It must say every mascot passes. A fault it reports is a fault of the kit:
   fix it in `motionkit/` (and say so in `docs/MASCOT-RIG.md`), never in the spec alone and never in the test.
3. Draw the four sheets (standing, every side, every expression, the poses, as `crew.py` does) and LOOK at them: is it that animal
   in black silhouette, do the clothes follow the body, is the face readable in every pose?
4. A part the presets lack (a trunk, wings, a tractor's scoop) is added to `motionkit/presets.py` as a new
   preset, with a one-line docstring where it is a function, so the next mascot gets it too. Only a one-off
   hero mascot is drawn by hand (`motionkit.drawn`, example `examples/mascot-lab/capi.py`).
5. A hero mascot drawn by hand that turns (`examples/mascot-lab/critters.py`, the owl) needs a second drawing of
   what the turn changes, as keys: the outline of body and head from the side, the beak or snout in profile, the
   toes along the ground (`_sides` makes the pair for facing right and left; `face` blends them in). Its feet go
   where its legs are, not on the body's surface; a thin part (a stalk, an ear) is rooted well inside what it grows
   from and merged with it alone (`a.skin(colour, join, group=...)`). `critters.drawn_right` checks all of this.
   That way of turning is for a round animal. A long one (a bee, a snail, a dog) gets a body with a place in
   space (`motionkit.turn`: `outline` round rings and balls, `nearer` for what comes in front from behind), with its marks and
   face drawn on it; the worked examples are `examples/mascot-lab/bee.py` and `snail.py`, and `critters.every_side`
   checks that it has a front, a back and everything between.
6. **Legs, wings, tails, beaks and feelers are never layers with an order.** On an animal that turns they are limbs in
   space (`motionkit.anatomy`), as many as it has: what is nearest is painted in front, point by point. Two ways:
   - *grown whole* (start here for a new animal): `anatomy.grown(fn)`, where `fn(pose)` returns the body as a `Tube` with
     everything that grows out of it as `kids`. Copy the nearest one in `examples/mascot-lab/beasts.py` (two, four, six,
     eight or twenty legs, wings, arms without bones) and change its forms; `gait` and `step` make it walk.
   - *on a hand-drawn body*: `an = Anatomy(art, view)`, the body as `Egg`s (`an.mass`), each limb with `an.grow`, then
     `an.behind()` before the body in the paint order and `an.front()` after it (the owl and the bee).
   Then `anatomy.wrong_layers` from every 30 degrees, standing and in a step, must return nothing.

## 3. Make it act

```python
P = character.standard_poses(ch)                     # rest, happy, wave, sing, oops, lean: scaled to this body
actor = ch.actor(lambda t: drawn.act([(0, P['rest']), (1, P['wave']), (3, P['happy'])], t, 0.8))
actor.draw(cv, t, x, ground_y, scale)                # breath, blinks and trailing parts come by themselves
```

- **Talk or sing**: `keys = character.say(lips_obj.at(t))` in the pose (see `motionkit.lips`: phonemes from
  espeak-ng, or Rhubarb on a dry voice; for a song use the vocal stem).
- **Turn**: `yaw` in the pose (degrees: 0 front, 90 facing right, 180 back) turns the whole mascot from its one
  drawing; `turn` and `nod` (-1..1) turn and tip the head alone to look at someone.
- **Feel**: `drawn.blend(pose, character.express(ch, 'worried'), 1.0)`; the names are `character.EXPRESSIONS`.
- **Cover ground**: `character.travel(ch, dist)` added to the pose; move `x` by the same `dist`.
- **Wear**: clothes and accessories are in the spec; a tag can be put on and off with the pose's `wear`.
- A story is several actors on one clock: who speaks is lip-synced, the others turn to the speaker
  (`clip_crew_talk`).
- **Loops and layers**: a loop (an idle, a dance, a walk) is a `timeline.Clip` of keyed poses with
  `stagger` (each part a few frames after the part it hangs on), played on a `timeline.Show` with a blink and a
  look on their own layers; `timeline.merge(pose, show.at(t))` puts it on any pose. A mascot that stands still
  must still move a dozen channels; `timeline.measure` counts them. The worked example is
  `examples/mascot-lab/critters.py` (`LIFE`, `dance_clip`, `travel`, `acted`, `Critter`).

## 4. Before the preview

`python examples/mascot-lab/lab.py --pops --only <clips>` (or the film's own pop check) must say `pops: none`.
Then the usual order of the make-video skill: contact sheet, checks, live preview, and the master only after
the person approves. Say plainly what you could not check (you cannot watch motion or hear sound).

## Limits today

Profile and back views come from wrapping the front drawing round a cylinder: they hold together but are plain (a
flat human profile, the same hands and feet from every side). A walker steps in place while it travels. A
vehicle's eyes are its windscreen, never its side. Shading is flat. A quadruped on four legs is `motionkit.animals`.
