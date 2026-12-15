---
name: Bus ride
status: ready
anchors: seat_1, seat_2, seat_3, stand, strap, door, display, ad, floor, person_h
preview: docs/img/scenes.jpg
group: everyday
good_for: the commute, strangers side by side, a phone in a crowd, the stop you miss, time passing on the way
moments: a verse on the way somewhere, the rush hour chorus, the doors that open on the punchline
dial: the first bus of a bright morning, nearly empty, to the evening rush, every seat taken and people standing, dark outside with lit windows and lamps
framings: wide (the bus), medium (the bench), close (the middle seat), door (the door and the stop button)
---
Inside a city bus, across the aisle: a bench of patterned seats under big windows where the street slides past
(shops, floors above, lamps and trees), poles, a grab rail with swinging straps, a folding door with a stop button,
ad cards and a route display over the windows.
Sit the cast with `scene.sit('seat_1', build)` (the point and height for `figure.person(..., 'sit-chair')`); stand
someone on `stand`: `strap` is where the raised right hand of the tallest cast closes ('point-up'). Write the next
stop on `display` and a line on `ad`. `dist` (pixels travelled) moves the street, so easing it stops the bus;
`doors` opens the door on the pavement and `stop` lights the button. Standing extras are drawn in front of the cast,
never in front of a cast seat.
