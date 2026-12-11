---
name: Open-plan office
status: ready
anchors: desk_1, desk_2, desk_3, screen_1, screen_2, screen_3, boss, door, clock, floor, person_h
preview: docs/img/scenes.jpg
group: team
good_for: establishing the team, gossip, the boss walking in
moments: intro, the establishing shot
dial: quiet rows of desks to chaos: papers in the air, everyone standing, the screens gone red
framings: wide, medium (along the front row), close (one desk)
---
Rows of desks seen from the front: monitors with their backs to the camera, a swivel chair behind each, a second
row further back with plain heads above the screens, a glass door, a clock, strip lights. The film sits its people
on `desk_1` to `desk_3` (the bottom of the chest, behind the front row's monitors), stands the boss on `boss` (feet,
by the `door`), and puts marks on the monitors' backs (`screen_1` to `screen_3`, boxes). The dial brings the chaos:
the heads in the back row stand up, paper flies, the glow behind the screens turns to the alarm colour. Options:
`paper` (0..1, default follows the dial), `door` (0..1 opens the glass door). Built from `motionkit/props.py`.
