# Physical sense

Answer every question under each shot from its close crops (`out/sense/shot-NN.png`), one line that starts with `- yes:`, `- n/a:` or `- fixed:` and says what you looked at. `python -m motionkit.sense` fails on an empty answer or one that starts with `- no`.

## Shot 1 orbit (0.00-3.00s)

**use**: Who uses what here? Does each person FACE the thing they use (a screen toward the eyes, a keyboard under the hands) and can they REACH it? Is nobody beside a screen that faces the camera?
- yes: Sam types, facing the monitor straight ahead (workdesk check: screen square to the eyes, at reading distance); both hands on the keys in every crop.

**support**: What does every thing stand, hang or lie on? Is its foot ON that surface (on a desk top seen from above, not on its far edge line), with nothing floating and nothing sunk into it?
- yes: mug and phone stand on the desk top plane, beside the keyboard; the monitor's plate foot is on the top behind the screen; the chair's castors are on the floor.

**hold**: What does each hand hold? Is the thing in the palm, sized for the hand, the fingers wrapping from OUTSIDE its outline and ending on it (never starting inside it, never passing through it)?
- n/a: nothing held; the hands lie flat on the keys.

**order**: Layer order: is every nearer thing drawn in front (a stand behind its screen, the desk top over the legs and under the forearms, a held phone behind the head when seen from behind)?
- yes: desk top over the legs, forearms over the keyboard, the monitor (nearer the lens) over the left hand.

**camera**: One camera: are people, furniture and devices seen from the same angle (a desk seen from above shows its top; a turned person sits at a desk turned the same way)? Proportions: a mug, a phone, a desk and a chair the right size for the person (workdesk.REAL_CM / BY_HAND)?
- yes: one camera for the person and every prop (yaw 70 to 20, pitch 15 to 12): the desk top, keyboard and phone show their tops as the person does; sizes from workdesk.BY_HAND and the body.

**motion**: Does every move have a cause (a push, a hand, wind, a reaction), start from rest and end at rest, and does a turned or warped thing stay steady while the camera moves (no shimmer)?
- yes: the camera orbit is the only move, eased in and out; no screen is visible in this shot, so nothing warped can shimmer.

## Shot 2 over_shoulder (3.00-6.00s)

**use**: Who uses what here? Does each person FACE the thing they use (a screen toward the eyes, a keyboard under the hands) and can they REACH it? Is nobody beside a screen that faces the camera?
- yes: Iris faces the screen, which faces her (we read it over her shoulder); the left hand is on the keys, the right hand at the keyboard's right end.

**support**: What does every thing stand, hang or lie on? Is its foot ON that surface (on a desk top seen from above, not on its far edge line), with nothing floating and nothing sunk into it?
- yes: the mug stands on the top right of the keys; the monitor foot on the top; the chair on its castors.

**hold**: What does each hand hold? Is the thing in the palm, sized for the hand, the fingers wrapping from OUTSIDE its outline and ending on it (never starting inside it, never passing through it)?
- n/a: nothing held.

**order**: Layer order: is every nearer thing drawn in front (a stand behind its screen, the desk top over the legs and under the forearms, a held phone behind the head when seen from behind)?
- fixed: from behind, the left hand went over her hair (the forearms were drawn in their own pass); they now stay in the figure's own depth sort, so the head covers the far hand.

**camera**: One camera: are people, furniture and devices seen from the same angle (a desk seen from above shows its top; a turned person sits at a desk turned the same way)? Proportions: a mug, a phone, a desk and a chair the right size for the person (workdesk.REAL_CM / BY_HAND)?
- yes: over-shoulder (yaw -62, pitch 20) for her, the desk and the screen alike.

**motion**: Does every move have a cause (a push, a hand, wind, a reaction), start from rest and end at rest, and does a turned or warped thing stay steady while the camera moves (no shimmer)?
- yes: a held shot; only the typed lines change on the screen (one affine map, no strips).

## Shot 3 coffee (6.00-9.00s)

**use**: Who uses what here? Does each person FACE the thing they use (a screen toward the eyes, a keyboard under the hands) and can they REACH it? Is nobody beside a screen that faces the camera?
- yes: Sam drinks from the mug, the screen still in front of him.

**support**: What does every thing stand, hang or lie on? Is its foot ON that surface (on a desk top seen from above, not on its far edge line), with nothing floating and nothing sunk into it?
- yes: the phone lies on the top; the mug left the desk because it is in his hand (it is not drawn twice).

**hold**: What does each hand hold? Is the thing in the palm, sized for the hand, the fingers wrapping from OUTSIDE its outline and ending on it (never starting inside it, never passing through it)?
- yes: the mug's handle is in his palm, three fingers curl through and round the handle bar on the lens side; the mug is about half a hand tall.

**order**: Layer order: is every nearer thing drawn in front (a stand behind its screen, the desk top over the legs and under the forearms, a held phone behind the head when seen from behind)?
- yes: the mug is in front of his chest; the monitor is nearer the lens than his left hand.

**camera**: One camera: are people, furniture and devices seen from the same angle (a desk seen from above shows its top; a turned person sits at a desk turned the same way)? Proportions: a mug, a phone, a desk and a chair the right size for the person (workdesk.REAL_CM / BY_HAND)?
- yes: three-quarter (yaw 48, pitch 14) for all of it.

**motion**: Does every move have a cause (a push, a hand, wind, a reaction), start from rest and end at rest, and does a turned or warped thing stay steady while the camera moves (no shimmer)?
- yes: a held shot, the face eased into 'enjoy'.

## Shot 4 face_and_screen (9.00-12.00s)

**use**: Who uses what here? Does each person FACE the thing they use (a screen toward the eyes, a keyboard under the hands) and can they REACH it? Is nobody beside a screen that faces the camera?
- yes: Iris types facing the screen; the screen is cheated 35 degrees toward the lens, the most a person still reads it at (workdesk.CHEAT_MAX), so her face and the screen show in one shot.

**support**: What does every thing stand, hang or lie on? Is its foot ON that surface (on a desk top seen from above, not on its far edge line), with nothing floating and nothing sunk into it?
- yes: mug on the top beside the keys, monitor foot on the top.

**hold**: What does each hand hold? Is the thing in the palm, sized for the hand, the fingers wrapping from OUTSIDE its outline and ending on it (never starting inside it, never passing through it)?
- n/a: nothing held.

**order**: Layer order: is every nearer thing drawn in front (a stand behind its screen, the desk top over the legs and under the forearms, a held phone behind the head when seen from behind)?
- yes: desk top over her legs, forearms over the keyboard.

**camera**: One camera: are people, furniture and devices seen from the same angle (a desk seen from above shows its top; a turned person sits at a desk turned the same way)? Proportions: a mug, a phone, a desk and a chair the right size for the person (workdesk.REAL_CM / BY_HAND)?
- yes: face-and-screen view (yaw 18, pitch 12) for everything; the screen's turn is drawn in the same camera, not faked.

**motion**: Does every move have a cause (a push, a hand, wind, a reaction), start from rest and end at rest, and does a turned or warped thing stay steady while the camera moves (no shimmer)?
- yes: held; the typed lines change only.

## Shot 5 phone (12.00-15.00s)

**use**: Who uses what here? Does each person FACE the thing they use (a screen toward the eyes, a keyboard under the hands) and can they REACH it? Is nobody beside a screen that faces the camera?
- yes: Sam looks down at the phone in his right hand; its screen faces his eyes (so from behind we see its back); the left hand stays on the laptop.

**support**: What does every thing stand, hang or lie on? Is its foot ON that surface (on a desk top seen from above, not on its far edge line), with nothing floating and nothing sunk into it?
- yes: laptop base on the top with its lid open 108 degrees, leaning away from him; the mug on the top beside it.

**hold**: What does each hand hold? Is the thing in the palm, sized for the hand, the fingers wrapping from OUTSIDE its outline and ending on it (never starting inside it, never passing through it)?
- yes: the phone stands in the palm, fingers across its back, the thumb on its edge; at three-quarter-back the hand covers most of it, as it would.

**order**: Layer order: is every nearer thing drawn in front (a stand behind its screen, the desk top over the legs and under the forearms, a held phone behind the head when seen from behind)?
- yes: the phone is in front of the laptop's lid and behind nothing; the head never overlaps it here.

**camera**: One camera: are people, furniture and devices seen from the same angle (a desk seen from above shows its top; a turned person sits at a desk turned the same way)? Proportions: a mug, a phone, a desk and a chair the right size for the person (workdesk.REAL_CM / BY_HAND)?
- yes: three-quarter-back (yaw -40, pitch 16) for him, the laptop and the desk.

**motion**: Does every move have a cause (a push, a hand, wind, a reaction), start from rest and end at rest, and does a turned or warped thing stay steady while the camera moves (no shimmer)?
- yes: held; only the typed lines change.
