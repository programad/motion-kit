---
name: Home kitchen
status: ready
anchors: sink, kettle, door, seat_l, seat_r, table, window, clock, counter, floor, person_h
preview: docs/img/scenes.jpg
group: everyday
good_for: breakfast, the morning rush, a family day, cooking, supper together, a whole day that passes in one room
moments: the kettle that boils, the toast that pops, two mugs across the table, the shopping coming in, supper under the lamp
dial: seven in the morning, the sun low and gold over the garden, the kettle boiling, toast in the toaster and two mugs steaming on the table, to half past seven in the evening: breakfast eaten and cleared, the plates dried in the rack, the sun's patch across the floor and the clock round, the shopping in and the fruit bowl full, then the window blue, the blind half down, the lamps on and supper for two with a pot between them
framings: wide (the kitchen), medium (the counter and the table), close (the pair at the table), sink (the tap under the window), counter (the kettle and the toaster)
---
A family kitchen straight on: a counter along the back wall under a window onto the garden (a hedge and a tree that
stirs in the wind), a tap and basin under it, a toaster, a kettle and jars on one side, a microwave on the other,
wall cupboards with strip lights under them, a fridge with notes on it and a clock over it, the back door with a
glazed top, a tiled floor, and a table with two chairs in front.
Stand people at `sink` and `kettle` (feet), in the back door on `door`; sit two at the table with
`scene.sit('seat_l', build)` and `scene.sit('seat_r', build)` (the point and height for `figure.person(...,
'sit-chair')`, `yaw=0` on seat_l and `yaw=180` on seat_r; the table is drawn over their knees). The chairs are made
for pop-sam: for a shorter build pass `sitters={'seat_l': build}` and `sit('seat_l', build, fitted=True)`, and the
chair is drawn to fit with the feet on the floor (seen from the side, hanging feet show). Put the film's own
things on `table` (the middle of the table top) or on the worktop at `counter`. `food=False` leaves the table and the
appliances bare and still, `lamp` (0..1) lights the lamps whatever the hour, `door` (0..1) swings the back door open
onto the garden. The fridge's notes are blank. A tall frame has no lamp over the table (its cord would cross the
window); the strip lights carry the evening there.
