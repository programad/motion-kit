---
name: Late-night desk
status: ready
anchors: seat, screen, monitor, window, clock, mug, desk_y, person_h
example: examples/scene-tour
preview: docs/img/scenes.jpg
group: team
good_for: the problem, a confession, "it works on my machine", a verse that sets up the hero
moments: verse, cold open, the problem beat of an explainer
dial: daylight and a tidy desk to 3 AM: the window goes dark, the clock turns, mugs and notes pile up, only the monitor lights the room
framings: wide (desk, window, clock), medium (the person and the screen), close (the seat), insert (the screen)
---
One person at a desk by a window, a monitor turned so the camera sees both the face and the screen. The film draws its own content in `screen`.

**One person working: `DESK.typist(ctx, t, dial, 'pop-iris', expr=...)`** draws the whole shot: the room, the person
seated with both hands on the keyboard, the desk, and their forearms over its top. It takes the place of `back`, a
person and `front`. A film that draws its own person on `seat` between `back` and `front` seats them too
(`'sit-type'`): someone who only stands behind the desk looks cut in half by it.

**New desk shots: use `motionkit.workdesk`** (one camera for the person, desk, monitor, laptop and held things, with
staging checks). This scene stays as an approved film drew it; its turned monitor is a flat approximation.
