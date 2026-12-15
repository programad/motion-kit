---
name: Dinner for two
status: ready
anchors: seat_l, seat_r, table, plate_l, plate_r, candle, between, window, floor, person_h
preview: docs/img/scenes.jpg
group: everyday
good_for: a date, an anniversary, a proposal, a business dinner, two people talking it over, the bill
moments: the first look across the candle, the toast, the question over dessert, the bill that arrives, the last two in the room
dial: seven in the evening, the sky still blue and gold over the city and every table taken, to near midnight, the city lit and the moon up, the candle burnt down, three courses come and gone, the bill on its dish, the other tables empty with their chairs up
framings: wide (the room and the window), medium (the table and the pair), close (the two faces across the candle), left, right (one face each), table (the table top)
---
A restaurant table for two by a tall window over the city, seen from the side: two bistro chairs facing each other
across a long white cloth, a candle, a bottle, wine glasses and plates, a pendant lamp above, and two more tables
further back with their own candles and diners.
Sit the pair with `scene.sit('seat_l', build)` and `scene.sit('seat_r', build)` (the point and height for
`figure.person(..., 'sit-chair')`, `yaw=0` on seat_l and `yaw=180` on seat_r; the cloth is drawn over their knees).
Put the film's own things on `plate_l`, `plate_r` (on the table top) and its words or a heart at `between`.
`food=False` leaves the plates bare, `bill=False` keeps the bill away, `crowd=False` empties the other tables. The
diners at the other tables turn their heads away, so no extra shows a face.
