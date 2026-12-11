---
name: Road trip
status: ready
anchors: car, driver, roof, hood, horizon, road, person_h
preview: docs/img/scenes.jpg
group: everyday
good_for: the commute, a journey, time passing, "are we there yet", a delivery on its way
moments: a travelling verse, a montage, the drive home at the end
dial: a bright morning on the open road to night with the lamps lit, headlights on and oncoming traffic
framings: wide (the road and the land), medium (the car and the roadside), close (the car), cabin (the driver's window)
---
A car seen from the side drives to the right while the world passes: far hills or a skyline, a row of houses and
trees, the verge with lamps and blank signs, the road, traffic the other way, bushes close to the camera, each layer
at its own speed. `dist` (pixels travelled; default `t * speed`) moves everything and turns the wheels: ease it to
zero growth and the car stops with the world. Options: `place` ('country', 'town', 'city'), `speed`, `dist`,
`car=False` (the film draws its own on `car`), `car_kind`, `car_col`, `driver` (a function for the film's own head, see
`vehicles.car`). `signs(t, **o)` returns the blank faces of the signs on screen, for the film's words. Built from
`motionkit/vehicles.py` and `motionkit/buildings.py`.
