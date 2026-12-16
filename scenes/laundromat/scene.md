---
name: Laundromat
status: ready
anchors: seat_l, seat_r, fold, washer, dryer, table, floor, person_h
preview: docs/img/scenes.jpg
group: everyday
good_for: waiting, a Sunday chore, strangers side by side, time going round, a late night alone, the lost sock
moments: watching the washing go round, two strangers on the seats, the wash moved to the dryer, folding the pile, the sock nobody claims
dial: a Sunday morning, the shop just open, one early washer turning and a full basket on the end seat, to late at night: the cast's wash in and round, then tumbling in the dryer, the other machines filling and emptying through the day, the folded pile done and the basket full again on the table, the high windows dark, one stranger's machine still going and a lost sock on the floor
framings: wide (the laundromat), medium (the seats and the washers), close (the seats), washer (the cast's washer door), fold (the folding table)
---
A self-service laundry straight on: a row of front-loading washers along the back wall (the washing tumbling behind
the glass in water and foam when they run), dryers stacked two high beside them (warm light inside when they run), a
shelf of soap over the washers, a clock, a strip of high windows with the sky of the hour, a ceiling fan turning, a
change machine and a board of blank notices, a row of three joined plastic seats, a laundry cart with a shirt on a
hanger, a chequered floor and a folding table.
Seat people with `scene.sit('seat_l', build)` and `scene.sit('seat_r', build)` (the point and height for
`figure.person(..., 'sit-chair', yaw=90)`, facing the camera with the washing going round behind them); stand someone
at the folding table on `fold` (the table is drawn over the legs). The cast's washer is at `washer` and its dryer at
`dryer` (door middles); `wash` (0..1) runs the cast's washer whatever the dial says, `crowd=False` keeps every other
machine still. In a tall frame the back wall is drawn a little smaller than the people at the front (it is further
in), and the cart stays out.
