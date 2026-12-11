---
name: City street
status: ready
anchors: walker, wait, seat, sign, window, poster, light, crossing, lobby, road, person_h
preview: docs/img/scenes.jpg
group: everyday
good_for: downtown, rush hour, the shop on the corner, waiting for the bus, a launch seen from the street
moments: an establishing shot, the world reacting, the wait, a crowd verse
dial: a quiet morning with a few cars to the evening rush: night, lit windows, both lanes full
framings: wide (the avenue), medium (the shop and the bus stop), close (the shopfront), stop (the bus shelter)
---
A downtown avenue seen from across the road: an apartment block, a shop with a blank sign, a glass tower, a second
shop, a bus shelter, a lamp, trees, a traffic light at a zebra crossing, a far skyline. Traffic passes in both lanes
(the near lane to the right, the far lane to the left) and fades in car by car as the dial rises. The film puts
people on `walker`, `wait` (standing at the stop) and `seat` (the shelter's bench), words on `sign` and `poster`,
goods in `window`. Options: `light` ('green', 'amber', 'red', 'flash'), `traffic` (0..1 scales how much passes),
`bus` (None, or 0..2: 0 off screen right, 1 standing at the stop, 2 gone left; the film eases it; its doors are on
the kerb side, away from the camera), `riders`. Built from `motionkit/buildings.py`, `motionkit/vehicles.py` and `motionkit/props.py`.
