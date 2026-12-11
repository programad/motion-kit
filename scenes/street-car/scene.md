---
name: Street and car
status: ready
anchors: car, roof, hood, driver, walker, visitor, door, lamp, road, person_h
preview: docs/img/scenes.jpg
group: everyday
good_for: the commute, the thing on the car, a chase
moments: verse, the setup of an everyday disaster
dial: a calm afternoon to dusk and a traffic jam: a queue of car roofs fills the near lane, lamps and windows come on
framings: wide (the street), medium (the home and the car), close (the car), door (the home's front door)
---
A residential street seen from across the road: a home with a door that opens (`door=0..1`), a neighbour, a fence, a tree,
a lamp, the pavement and a parked car at the kerb. People go on `walker` or `visitor`; things go on the car's `roof` or
`hood`. Built from `motionkit/buildings.py` and `motionkit/vehicles.py`. Options: `car=False` (the film draws its own
vehicle on `car`), `car_kind`, `car_col`, `car_layer='back'` (the car behind the cast, for someone standing in the road).
