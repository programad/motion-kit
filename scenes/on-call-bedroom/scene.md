---
name: On-call bedroom
status: ready
anchors: pillow, phone, edge, window, clock, floor, person_h
preview: docs/img/scenes.jpg
group: team
good_for: the 3 AM page, the cold open, the hook
moments: hook, intro
dial: asleep in the dark to the phone lighting the whole room
framings: wide (bed and nightstand), close (the face on the pillow), insert (the phone)
---
A dark bedroom seen from the side: a bed with someone under the duvet, a nightstand with the phone lying on it, a
window with the night outside, a clock at three. The dial lights the phone: it buzzes on the nightstand and its glow
reaches the whole room. Someone of the cast sleeps in it (`who='pop-sam'`); the film sits them up on `edge` and puts its
own screen on `phone` in the insert. Options: `sleeper` (0..1, someone under the duvet, default 1), `head=False` (nobody is drawn: the film draws its own sleeper), `buzz` (0..1,
default follows the dial), `hours` (the clock, default 3.05). Built from `motionkit/props.py`.
