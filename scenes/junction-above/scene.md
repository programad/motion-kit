---
name: Junction from above
status: ready
anchors: box, corner_1, corner_2, corner_3, corner_4, roof_1, roof_2, roof_3, roof_4, person_h
preview: docs/img/scenes.jpg
group: stage
good_for: traffic as a system, queues, load balancing, taking turns, a bottleneck, the city as a diagram
moments: an explainer verse, "one at a time", the system working (or waiting), a transition from the map to the street
dial: a quiet morning with a car or two at each light to the evening rush: night, headlights, a queue on every arm
framings: wide (the whole junction), close (the box where the roads cross), arm (the queue on the west arm)
---
A crossroads seen from straight above: two roads, four zebra crossings, a signal on each arm, and four city blocks
of roofs (skylights, roof units, a roof garden, a car park). The lights take turns: the east-west road flows while
the north-south one waits, then they swap; cars brake at the line and nobody stops inside the box. Traffic keeps
right. The film marks `roof_1..4` (boxes on the four blocks, clockwise from the top left), stands on `corner_1..4`
(the pavement corners) and points at `box`. Options: `cycle` (seconds for both turns, default 7), `cars=False`,
`green` ('ew' or 'ns' holds one road green and the other waiting; default the lights take turns).
