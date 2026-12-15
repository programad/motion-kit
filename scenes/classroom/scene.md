---
name: Classroom
status: ready
anchors: teacher, board, pupil_1, pupil_2, pupil_h, desk, window, clock, floor, person_h
preview: docs/img/scenes.jpg
group: everyday
good_for: school, a lesson, the explainer at the board, learning something new, back to school, exams
moments: the question to the class, the hand that goes up, the diagram that makes it click, the bell at the end
dial: a quarter to eight, the chairs still up on the desks and a clean board, to three in the afternoon, every seat taken, the board full of diagrams, books handed in and a paper plane on the floor, the low sun gold
framings: wide (the room from the back), medium (the teacher at the board over the class's heads), close (the teacher), board (the board's clean part)
---
A lesson seen from the back of the room: the chalkboard in its wooden frame with chalk and a duster on the tray, a
wall clock, paper flags along the top of the wall, the door, tall windows over the teacher's desk (an apple, a cup, a
pile of exercise books) and rows of double desks with pupils seen from behind, the nearest desk at the bottom of the
picture.
Stand the teacher on `teacher` and write the film's words in the `board` box (the scene draws its own chalk diagrams
only on the board's right part; `chalk=False` keeps them off). Sit the film's own pupils at the nearest desk with
`scene.sit('pupil_1', build)` (the point and height for `figure.person(..., 'sit-chair', yaw=-90)`, seen from behind;
their chair backs are drawn over them). `hand` (0..1) puts up a hand in the far row; `crowd=False` empties the seats.
The class is drawn from behind, so no extra shows a face.
