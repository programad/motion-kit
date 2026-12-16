---
name: Supermarket
status: ready
anchors: customer, cashier, shopper, belt, till, window, floor, person_h
preview: docs/img/scenes.jpg
group: everyday
good_for: the weekly shop, prices going up, the checkout, a shop worker's long day, empty shelves, the last customer
moments: the shopping riding the belt, the card on the reader, a shopper lost down the aisle, the shelves stripped bare, the lights going out at closing
dial: opening time, the shelves full and the aisle gleaming, someone in the shop's colours filling a shelf, the belt running empty and the morning in the windows, to closing time: shoppers in the aisle and the shopping on the belt all day, the bag filled, the shelves nearly bare and the pallet down to two boxes, the windows dark over the car park lamps, the belt stopped, the lights going out from the far end with one tube left flickering, a wet-floor stand and someone mopping
framings: wide (the aisle and the checkout), medium (the customer and the checkout), close (the cashier at the till), aisle (down the aisle)
---
Down a long aisle of shelves in one-point perspective, under rows of strip lights and a hanging board over each
aisle (a mark on it, no words), fridges glowing along the back wall, tall windows onto the car park on the side wall,
a pallet of boxes and a stack of baskets at the front, and a checkout in front: a belt with its divider, a scanner,
a card reader, the till's screen turned to the cashier and a bagging shelf.
Stand the shopper on `customer` (feet, at the end of the belt), seat the cashier with `scene.sit('cashier', build)`
(the point and height for `figure.person(..., 'sit-chair', yaw=90)`; the counter is drawn over the legs), and walk
people down the aisle with `scene.aisle(u, build)` (u 0 at its mouth .. 1 at its far end: the point and the height
there; draw them after back() and before front()). Put the film's own thing on the belt at `belt` or at the till at
`till`. `crowd=False` empties the aisle of extras, `goods=False` keeps the belt and the bag empty. The extras are
seen from behind, so no face but the cast's shows. The cashier sits nearer the counter in a tall frame (its stand-in
is drawn a little small there).
