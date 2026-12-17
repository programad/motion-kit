---
name: Stairwell
status: ready
anchors: hall, mid, landing, door, window, floor, person_h, stairs
preview: docs/img/scenes.jpg
group: everyday
good_for: moving day, coming home, the climb, the neighbour on the stairs, the lift that is out of order
moments: the first step up, meeting someone coming down, the boxes that never end, the door upstairs that opens
dial: moving day from eight in the morning, the stairwell empty and the timer light off, to the evening: the light clicks on, the boxes arrive at the foot of the stairs one by one and go up, the door upstairs opens on the flat's lamp, dusk in the landing window
framings: wide (the stairwell from the hall), medium (the flight), close (halfway up), landing (the door upstairs)
---
The stairs of a block of flats seen three-quarter from the hall below: a flight of eight steps with a runner up to a
landing, a balustrade on the open side, a rail on the wall, a flat's door and the mailboxes in the hall, the door of
the flat upstairs on the landing under a window. The flight is built from `figure.flight_steps` and `figure.rail_h` in
the figure rig's own camera, so a person on `figure.flight` lands on its treads: `scene.on_stairs(dist, build,
down=False, rail=None)` gives `(x, y, h, pose, kw)` for `figure.person(ctx, x, y, h, build, pose, **kw)`. With a hand
on the balustrade (`rail='R'` going up, `'L'` going down) front() draws the rail over the hand: call
`figure.hand_over(ctx, rig, nm)` after it; pass the climber's build as `rail_for=` to back() and front() so the rail
is at that hand's height. Stand people on `hall`, `mid` and `landing` with `pitch=scene.PITCH`. The steps are a
grown-up's (pop-sam's tread and rise). A child climbs them with the same call: where its straight leg would fall short
of a step (the rise is two fifths of pop-leo's leg), `on_stairs` lowers its hip just enough, eased in and out over a
third of a tread, so the knees bend deeper and every toe stays on its tread (a grown-up's pose is left exactly as it
was). A short-legged cartoon build (`cute`: the rise is three fifths of its leg) cannot take them a step at a time:
stand it on `hall`, `mid` or `landing`. `scene.stairs_report()` measures it, the child included: every planted heel
and toe on its drawn tread within a pixel, every hand within a few pixels of its rail.
