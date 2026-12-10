---
name: Night drive
status: ready
anchors: horizon, sun, city, car, edge, palm_l, palm_r, person_h
example: films built on it; the synthwave-80s style's preview
preview: docs/img/scenes.jpg
group: everyday
good_for: a road trip, going too fast, "where is this heading", the end of the world seen from the road
moments: the opening wide, a chorus on the road, the drive into the sunset at the end
dial: a calm neon night to a burning city, meteors and a red sky
framings: wide (the road to the sun), close (the car), horizon (the city and the sun)
---
A road on a glowing grid floor runs to a striped sun on the horizon, between dark mountains with neon rims and a city
skyline; palms at the sides sway. Drawn in the synthwave manner (`motionkit/neon.py`) but in any brand's colours.
`car_rear(ctx, x, y, w, t, ...)` draws an 80s convertible seen from behind on the `car` anchor (windshield, bucket seats,
tail-light band, chrome bumper, exhausts), with a seat callback to put the film's people in it (their waists sit at
`y - 0.6*h`, so draw them about `2*h` tall). The car is left-hand drive: the wheel shows ahead of the left seat (`wheel=-1`), so the
driver goes on the left point. `road_x(y, side, gap)` gives the road's edge at a floor height: stand a sign
or a billboard at `road_x(y, -1 or 1, gap)` so it stays on the verge and never on the road, and move it with `roadside(p, side, gap)`: it comes from the
horizon and grows as it nears, since on a moving road nothing beside it stands still. Options: `speed` (grid rows a second), `end` (0..1: the floor stops short of the horizon, the
edge of the world, and the road falls into the void), `city=False`, `palms=False`.
