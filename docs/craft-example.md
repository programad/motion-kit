# A worked example: from a song to a storyboard that passes

`docs/CRAFT.md` says what a good film does. This page shows one made from nothing, every step written out, so you
can copy the habit, not just the rules. The song is invented for this page (English, about 57 seconds, 120 BPM, so
a beat is 0.5 s and a bar 2 s). Its storyboard is [`example-storyboard.csv`](example-storyboard.csv), and
`python -m motionkit.storyboard docs/example-storyboard.csv` passes it.

## 1. The plot in five lines (CRAFT, section 1)

1. **Want**: Sam, the team lead, wants a five-minute standup.
2. **Goes wrong**: Dana's "quick update" turns into a forty-slide demo.
3. **Worse**: everyone adds "one small thing", the standup moves rooms, pizza is ordered.
4. **Turn**: Kit, the intern, says "no blockers" and leaves at minute one. The room freezes.
5. **Last laugh**: two hours later the deploy bell rings: Kit shipped the feature. Sam books a standup about standups.

**Cast with wants**: Sam (keep it short: a smile that sours), Dana (be seen: a laptop held like a stage prop),
Kit (get work done: headphones, a mug that says SHIP), the others (one more thing: hands up with sticky notes).

**Running object**: the timer. It is set to 5:00 and then only grows: 1, 3, 8, 12, 16, 47, 52, 55, 58, 61,
133 minutes. **Payoff**: it turns round at the end, back to "5 min" on the next invite, and the pizza tower falls.

## 2. The words, written to the plot

```text
Nine o'clock, the standup's set / five minutes, that's the deal we get
Dana says a quick update / shares a screen at minute eight
Just one small thing / just one small thing
Five-minute standup, forty-seven in / five-minute standup, pizza's coming in
The intern says no blockers / walks away
The room goes silent / who said she could stay away
Two hours thirteen, the timer cries / the deploy bell rings, surprise
(instrumental)
Next standup? Five minutes. / Sure.
```

Every line has a number or an object a picture can show (nine o'clock, five minutes, minute eight, forty-seven,
pizza, no blockers, two hours thirteen, the bell). The hook returns as the payoff ("five minutes").

## 3. The ideas round: three pictures per line, keep the one that acts it

For each line, write three pictures, then keep the one where something happens to a thing on screen. The two that
lost go in the `ideas` column, so a reviewer can see the choice was made.

| Line | Dropped | Dropped | Kept, and why |
|---|---|---|---|
| "five minutes, that's the deal" | a handshake | a hand showing five fingers | a thumb sets a phone timer to 5:00: the running object is born on screen |
| "shares a screen at minute eight" | a projector warming up | the screen filling with code | a "you are presenting" window slides over the whole film: the viewer is trapped in the demo too |
| "pizza's coming in" | a food truck at the window | a pizza on the projector | a courier backs in with a tower of boxes: the tower becomes the last shot's punchline |
| "the room goes silent" | a tumbleweed | the lights dim | everyone freezes mid-bite and one slice droops: silence you can see, with a cricket |

The first idea is usually the one that only illustrates the line. The third is usually the one that acts it.

## 4. The storyboard (17 shots, one every 3.4 s)

Open [`example-storyboard.csv`](example-storyboard.csv). Things to notice:

- **Places and a graphic**: the standup circle (home), the phone, the meeting room, the open office, the terminal,
  a split screen, and one shot that leaves the places (the shared screen). The home scene comes back more wrecked:
  chairs, a whiteboard, then the team has to move rooms.
- **Neighbours always differ** in at least two of place, framing, cast and colour, and no framing runs three times.
- **Every row has a verb, a prop and hits**: "the timer flips to overtime and keeps counting, red" with "flash on
  'five'; digits roll to 47; shake". Not "a phone", not "some effect".
- **Six kinds of seam and a smash cut**, each with a reason: a push into the phone, a whip to Dana, an iris out of
  the laptop into the shared screen, a flash for overtime, a brush to the new room, a mist for two hours passing, a
  smash cut on the last word.
- **The lyric moves**: top, band, left, bottom, right... never the same place twice in a row.
- **One row breaks a rule on purpose**: the 2-second deadpan "Sure." says why in `allow`.

## 5. What the reviewer found (docs/REVIEW.md)

A sub-agent that saw only the words, the storyboard and the brief in `docs/REVIEW.md` reviewed it twice.

**Round 1: 21 of 30**, under the bar of 22. Its findings and the fixes now in the CSV:

- The numbers disagreed: 47 minutes into a five-minute meeting is +42:00 of overtime, not 47:00.
- The team changed rooms with no picture of the move. Now they roll their chairs down the hall as the pizza arrives.
- Shot 11's only hit was a sound. Now the colour drains to grey and a slice drops onto the table with a dust puff.
- Shot 13 was a third phone insert that read poorly. Now it is the meeting room, the wall timer cracking itself
  and the team slumping onto the table one by one.
- The instrumental shot was dead. Now it is a split screen: Kit's CI badge turns green while the meeting's timer
  still climbs, until its door opens.
- The timer had no last beat. Now it clicks back to 5:00 on "Sure."

**Round 2: 22 of 30**, at the bar and no score under 3. Fixed: dusk at 11:13 in the morning became midday, and the
courier who stays in the room now waits to be paid. Still weak, as the reviewer said: the timer lives on four
devices (a wall clock, a phone, the shared screen, a wall screen) instead of one, and the turn in shot 14 rests on
small text ("by kit") that a phone screen may not show. A real film would fix both before building; this page
leaves them so you can see what a passing score still misses.

## 6. What the kit lacked (the kit notes)

Writing this storyboard found props the kit did not have yet: a timer that rolls into overtime, a "you are
presenting" banner, a calendar invite with Accept and Decline, a CI badge that turns green. A film that needs them
draws them in its `cast.py`, lists them in `kit-notes.md`, and after approval moves them into the kit
(make-video skill, step 11).
