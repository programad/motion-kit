---
name: Hallway
status: ready
anchors: hall, door, bench, keys, hook_l, hook_r, mat, mirror, floor, person_h
preview: docs/img/scenes.jpg
group: everyday
good_for: leaving home, coming home, the trip, the post that piles up, the keys you cannot find, the knock at the door
moments: grabbing the keys on the way out, the door that opens on someone, a letter on the mat, tying a shoe on the bench
dial: a Saturday morning with a suitcase packed by the door and every coat on the rack, to a week later: the keys, coats, shoes and suitcase gone, three days and nights in the side light, post piled on the mat, the tulips wilted, then the porch light, the door opening and the suitcase back in the doorway
framings: wide (the hall), medium (the door, the keys and the coat rack), close (the door), bench (the bench and the shoes)
---
The front hall of a home from inside, straight on to the front door: a frosted side light beside it, a fanlight over
it, keys on a hook by the light switch, a coat rack, a hall bench with shoes under it, a console with a mirror and a
vase of tulips, an umbrella stand, a runner from the door and a lamp hanging over it.
Stand people on `hall` and in the doorway on `door`; sit one on the bench with `scene.sit('bench', build)` (the point
and height for `figure.person(..., 'sit-chair')`). `door` (0..1) swings the door open onto the porch whatever the dial
says, `post` (0..1) sets how much post lies on the mat, `lamp` lights the hall lamp. Hang a coat from `hook_l` or `hook_r`, take the
keys from `keys`; the post's middle is `mat`.
