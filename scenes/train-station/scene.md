---
name: Train station
status: ready
anchors: wait, wait_2, seat, door, board, clock, sign, track, floor, person_h
preview: docs/img/scenes.jpg
group: everyday
good_for: the commute, waiting, a delay, a deadline that leaves without you, arrivals and goodbyes
moments: the wait, "the train has left", an arrival, a crowd verse
dial: an empty platform on a clear morning to the evening rush: a full platform, every row of the board late, the lamps on
framings: wide (the platform), medium (the door and the people waiting), close (one person waiting), board (the departure board)
---
A platform seen from behind the people waiting: the far wall with a blank name plate, the track, a commuter train,
the platform with its safety line, a bench and a bin, and a canopy overhead with a hanging departure board and a
clock. The film stands its cast on `wait` and `wait_2`, sits someone on `seat`, writes on `board` and `sign`, and
walks people to `door` (where a door of the stopped train opens onto the platform). Options: `train` (0 not here
yet, 1 stopped at the platform, 2 gone: ease it from 0 to 1 for an arrival and on to 2 for a departure; default 1),
`crowd=False`, `rows=False` (the film draws its own board), `hours` (the clock at dial 0, default 8.1).
