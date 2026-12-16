---
name: Library
status: ready
anchors: seat_l, seat_r, book_l, book_r, shelf, window, clock, floor, person_h
preview: docs/img/scenes.jpg
group: everyday
good_for: studying, exams, research, a quiet afternoon, finding the one book, working late, whispering
moments: two readers across the lamp, a page turned, a look up from the book, the browser at the shelves, the lamps coming on, the last ones at closing time
dial: a winter afternoon, the low sun through the arched window laying a beam and the trees' shadows across the floor, every seat at the table taken and books piled at its ends, to closing time at night: the beam reddening and sliding away, the lamps coming on one by one, the other readers leaving, the piles going back to the shelves and the ladder along its rail, the window dark with the moon, the room dim and the empty chairs pushed in
framings: wide (the reading room), medium (the table and the pair), close (the pair over their books), window (the window and the clock), shelf (the bookcase and the browser)
---
A public reading room straight on: tall bookcases full to the ceiling along the back wall either side of a tall arched
window with bare trees stirring outside, a library ladder hooked on its rail, a long-case clock with its pendulum
swinging, a parquet floor with a long rug, and a long reading table with a green top, balanced-arm lamps, open books
and piles of books at its ends.
Seat the pair with `scene.sit('seat_l', build)` and `scene.sit('seat_r', build)` (the point and height for
`figure.person(..., 'sit-chair', yaw=90)`, behind the table facing the camera; front() draws the table over their
laps); their books are at `book_l` and `book_r` on the table top. Stand a browser on `shelf` (feet at the bookcase
past the end of the table: on the right in a wide frame, on the left in a tall one). In a wide frame two other readers
sit at the ends, heads bowed (no faces), and leave as the dial goes; `crowd=False` leaves them out, `lamps` (0..1)
switches the lamps whatever the dial says. The ladder only travels in a wide frame.
