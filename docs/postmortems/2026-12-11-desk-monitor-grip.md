# Postmortem: the desk, the monitor and the mug took seven review rounds

One music video (comic-panel style, a person at a desk at night) passed every automatic gate on its first render
(check, forensics, sync, pace, storyboard, outside review 22/30). The owner then sent seven rounds of notes on
the same three things in the desk shots:

| Round | Owner's note | What changed |
| --- | --- | --- |
| 1 | The mug floats near the face; the DEPLOY button is a flat oval; the desk mugs sit on top of each other | `figure` grip + `hand_over`; `props.push_button`; mugs in one row |
| 2 | The monitor stand floats; the desk is "just a line" | Desk top plane, stand on the desk |
| 3 | The stand is drawn over the screen | Neck clipped below the screen |
| 4 | The stand's foot is a plain oval and the pole still enters the screen; the fingers cut through the mug | Plate foot behind the screen; `figure.wrap` |
| 5 | The desk line runs through the stand; the fingers start inside the mug; the whole scene makes no sense: the monitor faces the camera and the person sits beside it | Desk rebuilt (top, front, drawers, chair, floor, keyboard); fingers curl from outside the mug |
| 6 | The monitor now faces the other way | Turned toward the person in perspective (in strips) |
| 7 | The monitor shakes | One smooth affine map clipped to the trapezoid (strips shimmered as the camera moved) |

## Root causes

1. **The scene's staging was wrong from the start, and nothing asks "can this person use this thing?"**
   `late-night-desk` drew the monitor facing the camera with the person beside it: a stage set, not a workstation.
   Every check looks at the frame (safe area, overlaps, text, pops, sync). None looks at the story's geometry: who
   faces what, what they reach, what they look at. Patching the stand, the foot and the line one by one hid the
   real problem until round 5.
2. **The kit is flat 2D with no shared camera.** People have a yaw (3/4 views), but props and scenes do not. A
   monitor, a laptop, a desk and a chair cannot be drawn "turned 30 degrees toward the person" from one camera, so
   the turn was invented in the middle of review, first as a tilt (wrong way), then as strips (shimmer), then as a
   single affine map.
3. **Contact and support are prose rules, not code.** "A thing stands on its surface" and "held things are gripped"
   were already in `docs/RULES.md` from 9 Dec, written after the same desk scene's mugs floated. They were not
   applied because nothing fails when they are broken: a prop is placed by pixel numbers in the film, a hand is
   drawn by the rig, and nobody checks that the mug's foot is on the desk top or that fingers wrap the handle.
4. **Good parts from earlier films were not reused.** The 3D red button existed in the previous film's own
   `cast.py`. It was never moved into the kit after approval, so `python -m motionkit.catalog button` could not
   find it, and this film drew a flat oval again. Many agents work at once, and "promote after approval" lags.
5. **QA looked at the wrong size and the wrong moment.** Contact sheets at a quarter size show composition, not a
   finger crossing a mug edge or a pole crossing a bezel. Stills cannot show shimmer that only appears when the
   camera moves. The full-size, per-shot close look at every contact (asked for in RULES) was skipped under time
   pressure.
6. **The fixes treated the symptom named in each note.** Each round fixed exactly the remark and nothing around it,
   so the next nearby problem surfaced in the next round.

## What would have caught it (backlog for the kit)

- **A staging check per shot:** a character who uses a device has a `uses=` link; the check fails when the device's
  screen normal points away from the head (more than about 60 degrees) or the hands cannot reach its input.
- **One prop camera:** props that have a front and a side (monitor, laptop, phone, desk, chair, keyboard, TV) take
  the same `yaw` as people and are drawn from one shared perspective map. One smooth map per object, never strips;
  test every warp with the camera moving.
- **Support as data:** a scene's `layout()` declares its surfaces (desk top, shelf, floor) as polygons; `place(prop,
  on='desk')` returns the point, and the check fails when a prop's base is off every surface or floats above it.
- **A hold contract:** `figure.hold(ctx, rig, prop, hand)` draws back fingers, the prop, then front fingers wrapped
  from outside the outline; held props are only drawn through it, so a hand cannot pass through what it holds.
- **Promote on approval, enforced:** `catalog --missing` also lists film-local helpers that an approved film defines
  (a drawn prop, a button), so the next film finds them.
- **A close QA sheet:** `render --sheet --close hands,props` writes full-size crops around every hand and every
  placed prop for each shot; a moving camera shot also gets a two-frame difference crop to show shimmer.
- **A starter set to test against:** one sheet with a person at a desk, at a laptop, on a sofa with a phone, holding
  a mug, a phone and a pen, at yaw 0, 30, 60 and 90. Every change to figure, props or the desk scenes renders it.

## What was built (11 Dec, after this postmortem)

- **One camera for people and props: `motionkit/workdesk.py`.** The person's rig now takes a camera `pitch`
  (figure `Rig.proj`; 0 keeps every old sheet identical), and the desk, chair, monitor, laptop, keyboard, mug,
  phone, can and bottle are placed in the seated person's own frame and drawn with the same yaw and pitch. Sizes
  come from the body part that uses them (desk top under the forearms, seat at the knee, screen under the eyes at
  about 1.25 arm lengths, held things by the hand: `BY_HAND`, with real sizes in `REAL_CM`). Layer order comes from
  the geometry (the desk top over the legs and under the forearms, the chair back by the camera's side, a far hand
  behind the head). Screens are one affine map (exact in an orthographic camera; nothing to shimmer).
- **Staging and grip checks in code**, run on 5 builds x 8 views x 2 devices x 5 grips (`--check`), with self-tests
  that a monitor facing the camera and a mug away from the palm are still caught. The checks found three real bugs
  on their first runs: the small build's mug placed off the desk and then on the laptop, a laptop lid leaning toward
  the person, and the far hand drawn over the head from behind.
- **The honest answer to "face and screen in one shot".** A screen that faces the eyes and a face that faces the
  screen point at each other, so one camera sees at most one of them square on. `view_report()` prints it for every
  view. The `face-and-screen` view turns the screen 35 degrees off the eye line (the most a person still reads it at),
  which shows both at about 0.3. That is what the desk film's fake perspective was approximating.
- **`motionkit.sense`, a required step before every preview** (make-video skill, RULES): full-size crops of every
  hand, held thing, screen and desk item from three moments of every shot, the kit's own findings, and a `sense.md`
  that must answer six questions for every shot (use, support, hold, order, camera, motion).
- **`examples/desk-reel`**: the starter set the backlog asked for (orbit, over-shoulder, a mug by its handle, the
  face-and-screen view, a phone in the hand), and it passes `sense`.

Still open: `scenes/late-night-desk` keeps its flat drawing (an approved film uses it); new desk shots use
`workdesk`. Pens, books, steering wheels and sofa-with-phone shots are not in `workdesk` yet. Shimmer is checked by
construction (one affine map), not by a two-frame difference crop.
