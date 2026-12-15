---
name: AI mascot room
status: ready
anchors: stand, float, visitor, screen, alcove, floor, person_h
preview: docs/img/scenes.jpg
group: machine
good_for: an AI as a character with a body of its own, in a screen or floating in the room
moments: the AI's verse, the reveal
dial: asleep to fully awake: every screen in the room turns on, one after the other, then the ring behind the mascot and the string of lights, and the room is lit by them
framings: wide (the room), medium (the alcove, the stand and the screens beside it), close on the mascot, insert (the big screen; upright, the big screen with the mascot under it)
---
A room where the AI lives. In the middle an arched alcove with a round stand under a spot lamp: the mascot's place.
Around it screens of every size, each with a wordless picture (a wave, lines of code, bars, a radar), a shelf, a
desk with a laptop, cables on the floor to the stand; a plant and a floor cushion in front. Asleep (dial 0) the room
is dark and one standby light breathes on the stand. As the dial rises the screens wake one by one, the spot comes
on, the lights round the stand fill in, and last the ring of light on the wall behind the mascot and the string of
lights along the ceiling: fully awake, the room is lit by its screens. The film brings its own mascot
(`motionkit/mascots.py`, `robots.py`; the design is always original): it stands it on `stand` (feet, on the stand's
top), hovers it over `float`, or puts its face on `screen` (the big screen's box); whoever talks to it stands on
`visitor`. `screens(dial)` gives every screen's box and how far it is on, for a film that draws its own pictures.
Options: `spot` (0..1, default follows the dial), `blank_screen=True` (the big screen lights up empty, for the
film's picture), `blank=True` (every screen does). The laptop cofounder in examples/one-user was the first version
of this room.
