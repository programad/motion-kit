---
name: Launch button
status: ready
anchors: operator, hand, button, countdown, readout, label, floor, person_h
preview: docs/img/scenes.jpg
group: startup
good_for: deploy on Friday, the release, the countdown before a drop
moments: the drop, pre-chorus countdown
dial: a covered button to pressed, the room flashing: the guard down and every lamp in the ok tone, the guard open and the room amber, the button down, the beacons turning and the whole room in the alarm tone
framings: wide (the control room), medium (the console and who stands at it), close on the button (under its guard), insert (the countdown display)
---
A control room seen from the front. Across the foreground a console with one big push button under a clear guard, on
a housing with warning stripes, between gauges, switches, a key and a small readout; behind it a wall with a blank
countdown display, two side screens, racks, and two beacons hanging from a ceiling duct. The dial is the launch:
at 0 the guard is down and the room calm; by 0.42 the guard has swung open on its side hinge (away from whoever
presses, so no arm has to reach over it), the switches are up and the lamps amber; from 0.56 to 0.68 the button goes
down; by 0.86 the beacons turn and the room flashes. The film stands whoever presses on `operator` (feet, behind
the console), lands the hand on `hand` (`hand(dial)` follows the cap as it sinks; draw the hand after `front()`,
with a figure `figure.arms_over`), and writes its countdown into `countdown` (the wall display: the `insert` framing
holds it clear of every head) or `readout` (the small screen on the console); `label` is the blank plate on the
button. The button is `props.push_button`. A figure `person_h` tall shows from the chest up over the console; a
shorter character needs something to stand on. Options: `cover`, `press`, `flash` (each 0..1; by default they
follow the dial, and `phases(dial)` returns the three).
