---
name: Timeline ribbon
status: ready
anchors: card_1 .. card_n, pin_1 .. pin_n, marker, start, now, now_card, guide, person_h, horizon, events
preview: docs/img/scenes.jpg
group: stage
good_for: history, then and now, a release history, how we got here
moments: the when beat, an intro that recaps, a montage of years
dial: first light and a dotted trace to full day: the ribbon draws on behind a marker, each pin rises and its card opens as the marker passes, the sign at the end lights when it arrives
framings: wide (the whole way), medium (long ago: the far end), close (the middle pin and its card), insert (the sign at now)
---
A ribbon of years winding through open country from long ago (far and small) to now (near): standing stones, a
windmill, a house and a few towers along it, so the way reads as a journey and not a ruler. The film writes each
event into its card (`card_1` to `card_n`, boxes) and "now" onto the sign's board (`now_card`); its narrator stands
on `guide` (feet, on the near rise). `events` sets how many pins, 4 to 8 (default 5): pass the same number to
`layout()`, `framings()`, `back()` and `front()`. `TL.at(i)` is the dial that rests the marker on pin i with its
card open, `TL.on(i)` a camera key on that pin and card, `TL.along(u)` any point of the ribbon, and
`layout(dial=d)['marker']` where the marker is. Options: `marker=False` (the film's own traveller rides `marker`),
`cards=False` (the film draws its own cards on the boxes). 16:9 runs left to right with the cards in two rows above;
9:16 comes down the screen with cards on alternate sides and a landmark across from each (there `wide` and `close`
hold whole cards; `medium` and `insert` are for the land and the sign). The standing stones, the windmill, the sign
and the marker are drawn in the scene; the house, the towers and the trees are `motionkit/buildings.py`.
