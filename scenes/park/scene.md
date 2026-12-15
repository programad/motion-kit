---
name: Park
status: ready
anchors: seat_1, seat_2, bench, path, lamp, pond, sky, floor, person_h
preview: docs/img/scenes.jpg
group: everyday
good_for: two strangers on a bench, a talk outdoors, a break, waiting for someone, the weather turning, a bad day, a quiet ending
moments: the chat on the bench, the first drops, the lamp coming on, the one who stays in the rain
dial: a sunny afternoon with pigeons on the path, ducks on the pond and people strolling far off, to dusk in the rain: clouds come over, the wind takes the leaves, the pigeons fly, puddles spread on the path, the lamp comes on and shines in them, the last walkers hurry by under umbrellas
framings: wide (the park), medium (the bench, the tree and the lamp), close (the two on the bench), pond
---
A city park: a bench facing the camera by a gravel path that runs off toward the far trees, a big tree, a lamp post,
a litter bin, a pond with ducks and reeds, flowers along the bottom of the picture and the towers beyond the trees.
Sit the cast with `scene.sit('seat_1', build)` (the point and height for `figure.person(..., 'sit-chair')`, facing the
camera; turn the yaw toward 60 or 120 to face the other seat); stand someone on `path`; write in `sky`.
`rain=False` keeps the same dusk dry, `crowd=False` takes the walkers away, `birds=False` the pigeons and ducks. The
walkers stay far off on the path, too small for faces.
