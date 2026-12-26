# The review: a second opinion that did not write the film

The author of a film is the worst judge of it. Twice in every film, a reviewer that did not write it looks at what
a viewer will see, scores it, and names what to fix, before the person who asked for the film sees anything.

## Who reviews

Use the strongest separation your tool allows, and say in the brief which one you used:

1. **A sub-agent** (Claude Code's Agent tool, or any tool that starts a fresh agent): give it only the inputs below.
2. **A new session or chat** in any assistant (Codex, ChatGPT, another Claude): paste the brief below and attach the
   pictures. The author pastes the answer back into `films/<slug>/review.md`.
3. **Neither available**: review it yourself in a separate step, after writing down the plot again from the
   pictures alone, without the code open. Say in the brief that this was a self-review; it is the weakest kind.

The reviewer never gets the code, the brief's reasoning or the author's opinion of the film. It gets what a
viewer gets, plus the words.

## When

| Pass | Inputs | Before |
|---|---|---|
| Storyboard review | the words (lyrics or script), `storyboard.csv` | building any shot |
| Film review | the words, the contact sheet (`--sheet`, one frame per shot), the seam sheet (`--seams`), the pace report | the final render |

## The brief (copy it as it is)

```text
You are reviewing a motion-graphics film you did not make. Be demanding: your job is to find what is weak, not to
praise. You get the words of the film and pictures of it (a storyboard table or a contact sheet with one frame per
shot, in order). Do not ask for the code.

1. Tell the plot in five lines from the pictures alone, as if the sound were off: who wants what, what goes wrong,
   how it gets worse, the turn, the last laugh. Where you cannot, say which shots lose you.
2. Score each of these from 1 to 5, with one line of evidence (a shot number) for each score:
   - Plot: the pictures alone tell a story with a turn and a payoff.
   - Literal props: each line's key word is a thing on screen (a price is a tag, a payment is a receipt).
   - Running object: one thing comes back, visibly grows, and lands the ending.
   - Variety: no two neighbouring shots look alike (place, framing, cast, main colour); places come back changed.
   - Acting: faces and poses change on the words; characters react to what happens.
   - Effects: something visible lands every one to two seconds, each for a reason (a hit, a seam, a punch).
3. Consistency: the same character looks the same size, colours and clothes in every shot; a prop does not change
   or vanish without a reason; text stays inside its card and inside the frame; things stand on their surfaces.
   Compare a head accessory to its attachment points before, during and after a turn. Does the far
   earcup slip across the cheek? On a mug, trace the loop under the thumb to both joins on the side wall.
   For a group handoff, cover the labels. Which seat changed and what detail connects the two occupants?
   For a reflection, identify the surface and compare the seat, hands and feet with the direct view.
   For words carried across a cut, check both faces at the midpoint of the transition. Flag any clue
   that gives away the turn before its intended close-up. If the supplied frames omit that moment, say so.
4. Name the three weakest shots, and for each one a concrete better picture (what is on screen, what moves, what
   lands on which word).
5. List anything the film had to draw by hand that a reusable kit of props, places or effects should have had.

Answer as: the five-line plot, the six scores with their total out of 30, the consistency findings, the three
weakest shots with their fixes, the kit gaps.
```

## What the author does with it

- Save the answer in `films/<slug>/review.md`, with which kind of reviewer it was.
- **The bar**: 22 of 30 or more, and no score under 3. Below it, fix the weakest shots first and review again
  (at most three rounds; then show the person the film with the review and say what is still weak).
- Fix every consistency finding; they are errors, not taste.
- Copy the kit gaps into `films/<slug>/kit-notes.md` (make-video skill, step 11).
- Show the person the score and the three fixes you made with the film, in one or two lines.
