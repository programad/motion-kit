---
name: Beach
status: ready
anchors: seat_1, seat_2, umbrella, shore, shore_h, towel, sun, sky, floor, person_h
preview: docs/img/scenes.jpg
group: everyday
good_for: a holiday, time off, summer, a slow day, the end of something, watching the sunset together, a postcard
moments: the long exhale in the chair, the walk to the water, the tide taking the castle, the sun touching the sea
dial: early afternoon, the sun high, the tide out, a sandcastle by the water, swimmers and other umbrellas along the beach, to sunset: the sun sinks into the sea and lays a road of light on it, the sky goes gold and pink, the tide comes in and takes the castle, the swimmers come out and the others pack up and go
framings: wide (the beach), medium (the chairs under the umbrella), close (the two in their chairs), shore (the water's edge and the castle), sunset (the sun on the sea)
---
A sandy beach: two low folding chairs facing the camera under a striped umbrella, the sea rolling in behind them with
a sail on the horizon, a striped towel with a bag, flip-flops and a bucket and spade, a sandcastle by the water,
shells in the sand, gulls overhead and other people under their umbrellas further along.
Sit the cast with `scene.sit('seat_1', build)` (the point and height for `figure.person(..., 'sit-chair')`, the sea
behind them); stand someone on `shore` at `shore_h` tall (further off than the chairs, so smaller; the tide stops
just short of it); kneel someone on `towel`; write in `sky`. `crowd=False` empties the beach, `gulls=False` and
`castle=False` take those away. Everyone else is far off or seen from behind, so no extra shows a face.
