---
name: Waiting room
status: ready
anchors: seat_1, seat_2, seat_3, counter, door, clerk, display, clock, window, floor, person_h
preview: docs/img/scenes.jpg
group: everyday
good_for: a clinic, the appointment, waiting for news, bureaucracy, "take a number", a long wait
moments: the wait before the verdict, a verse that drags, the call ("next!"), the door that opens
dial: an empty room at half past eight to every seat taken at five, the water cooler running dry, cups in the bin, magazines spread out, dusk in the window
framings: wide (the room), medium (the seats and the door), close (the door and its call lamp), counter (the reception)
---
A clinic's waiting room: a row of linked seats under a window, the consulting room's door with its call lamp, a
number display, a water cooler, a side table of magazines and the reception behind its glass screen.
Sit the cast with `scene.sit('seat_1', build)` (the point and height for `figure.person(..., 'sit-chair')`, hips on
the seat); stand people on `counter` and `door`; pass `clerk=` a function that draws the receptionist on `clerk`
(the counter is drawn over it). Write the number on `display`; `call=1` lights the lamp and the display's frame, and
`door` (0..1) swings the door open. The extras hide their faces (a phone, a magazine, a cap).
