---
name: Service counter
status: ready
anchors: customer, clerk, counter, stamp, ticket, shelf, clock, floor, person_h
preview: docs/img/scenes.jpg
group: everyday
good_for: paperwork, approval, the stamp, waiting in line
moments: verse, the rule or the catch
dial: a short queue to an endless one, the clock running on
framings: wide, close (the counter), insert (the stamp)
---
A public office seen from the side: a counter with a glass screen, the clerk's side with binders on shelves and a
stamp on the counter, the public's side with queue posts and a blank number board. The film stands its person on
`customer` and the clerk on `clerk` (feet), puts its word under the stamp (`stamp`, a box on the counter) and on the
board (`ticket`). The dial grows the queue behind the customer, plain figures that shuffle, until it leaves the frame
and doubles back along the wall, and runs the clock on. Options: `press` (1 rests the stamp on the form, 0 lifts it a hand high: ease 1, 0, 1 for a stamp), `queue=False`
(the film draws its own). Built from `motionkit/props.py`.
