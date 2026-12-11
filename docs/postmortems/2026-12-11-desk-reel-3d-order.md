# Postmortem: the desk reel needed seven more rounds for layer order, grips and geometry

After the first desk postmortem (`2026-12-11-desk-monitor-grip.md`), people at desks moved to `motionkit.workdesk`.
It has one camera for the person, chair, desk and devices. The owner then reviewed `examples/desk-reel` seven
more times. Each round found something drawn in the wrong layer, a hand that no hand could make, or a desk that
no carpenter would build. All seven rounds are approved now.

| Round | Owner's note | What changed (all in `motionkit/workdesk.py` unless named) |
| --- | --- | --- |
| 1 | Fingers held the mug outward; the chair stood in front of the feet | Things sit on the inside of the palm; the chair is ordered against the feet and hips |
| 2 | Feet over the chair; the stand past the desk; fingers bent backward; the elbow in front of the torso; a short laptop; the phone behind the hand; an off-centre chair post | `motionkit/occlude.py`: 3D volumes, the order comes from rays toward the lens, and pieces that hide each other are cut in two. The desk grows to hold the stand; laptops have real proportions; fingers cross the handle toward the mug; the phone is drawn over the palm when the screen is seen |
| 3 | The butt and legs in front of the seat; a "bald" head under the hair from behind; the far elbow on the chest | Legs are two pieces (the whole legs under the seat, the thighs again over it); the hair is drawn again over the head from behind; the torso is cut at the desk top along the axis the camera sees longer |
| 4 | The hair over the sleeve; the desk legs in front of the top, standing out from the panel | The hanging hair is its own layer under both upper arms; the desk is one box (legs at the corners, panel flush between the far legs, legs and panel always under the top) |
| 5 | The fingers on the handle still bent outward; a chair spoke across a shoe | By the handle the wrist bends so the hand lies across the bar, closed (`'handle'` hand shape); the base turns so one spoke points between the feet |
| 6 | The monitor sank behind the desk; a light spike by the wrist; the owner asks for a thin line where same-coloured arms cross the body | Everything on the desk is drawn after its top; arms rest against the sides and a far arm gets cloth between it and the body (`rig.arm_web`); `figure.seamed` |
| 7 | The line went round the whole arm | Only the arm's two straight sides, clipped to the torso or to its own upper arm when folded, kept on the part itself |

## Root causes

1. **Order from samples, not from the model.** Ray samples decide most of the order, but a thin sliver can pass
   between the samples (the monitor over the desk top, legs under the top). Some relations are true by
   construction: what stands on the top is above it, and what hangs under it is below it. Those are now fixed
   constraints, and `check` tests them separately from the rays.
2. **A check that tests the wrong thing passes the wrong picture.** The finger check tested the fingers that wrap the
   handle. The fingers the owner saw were the hand's own, pointing up along the bar. The check now tests the
   shot's own frame (the coffee shot) and the hand's direction against the bar.
3. **Real space can read as a mistake.** The gap between a far arm and the body is real, but at film size it
   reads as a white spike. The same holds for a chair spoke under a shoe. Where the picture cannot tell real
   space from an error, the arms and the base change, and a check finds the space (`arm_gaps`).
4. **Furniture was built per view, not as an object.** The desk's legs were inset and ordered by depth alone. They
   only looked right from some sides. One box, with its parts in fixed relations, is right from every side.

## What now holds for every film

- One 3D model decides what covers what. Facts that are true by construction (on top of, hanging under, through a
  loop) are fixed constraints, and each one has its own check and a self-test that proves the check fails on
  the old picture.
- Every remark is tested on the frame where it was seen: the self-test draws that shot's yaw and pitch.
- Hands: a thing sits on the inside of the palm, fingers curl toward what they hold, and a handle grip is a
  closed hand lying across the bar.
- Furniture is one object: a desk is a box with legs under its corners, a chair base keeps its spokes out of
  the feet, and things on a desk are drawn after its top.
- Layers of the body: hanging hair goes under the shoulders and sleeves while the face shows, and over the head
  from behind; thighs go over the seat and shins under it.
- Same-coloured parts get two straight lines a little darker than the cloth, only along the sides where they
  cross. The line never goes round a joint.
- Before a remark is called fixed: render every view and build at full size, look at a 4x crop of the detail,
  run `workdesk --check`, the figure checks, `sense`, `render --check` and `catalog --missing`, then restart the
  live page.
