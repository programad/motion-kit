---
name: Car seats
status: ready
anchors: driver, passenger, wheel, rear, horizon, dash_y, person_h
example: the synthwave-80s style's first film
preview: docs/img/scenes.jpg
group: everyday
good_for: who is driving, an argument in the front seats, two faces reacting to the same thing
moments: a verse between two characters, the reaction shot, the swap of seats
dial: a calm road behind them to the world ending behind them (red sky, a burning horizon)
framings: wide (both seats), driver (close on the driver), passenger (close on the passenger)
---
An open convertible seen from its hood, through the windshield: two bucket seats facing the camera, the driver on screen
right behind the steering wheel (`widgets.steering_wheel` from the back), the passenger on screen left, and behind them
the rear deck and the road running away under the open sky. The
film puts two people (or a person and a robot) on the `driver` and `passenger` anchors between `back()` and `front()`:
the dashboard and the wheel hide their legs. Options: `speed`, `end`, `wheel=False` (an empty driver's seat with no wheel
in front is never what a car has; keep it unless the film hides the wheel on purpose).
