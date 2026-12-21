# Scenes

The places a film can happen in, one folder each, and a guide to which place carries which moment. The
`make-video` skill offers them; `python -m motionkit.scenes` lists them.

A scene is **ready** when `scenes/<name>/scene.py` draws it, and a **recipe** when only its `scene.md` is written:
the first film that needs it builds it, and it is ready for every film after (the same way a recipe style becomes
ready). All 50 scenes here are ready; a new idea starts as a recipe.

![Every ready scene, wide at dial 0 and at dial 1](../docs/img/scenes.jpg)

```bash
python -m motionkit.scenes                                  # every scene: status and what it is good for
python -m motionkit.scenes standup                          # only those that mention a word
python -m motionkit.scenes --sheet out/scenes.png           # every ready scene, in the default brand
python -m motionkit.scenes --sheet out/s.png --brand films/x/brand.json --only server-room,terminal
MK_SIZE=1080x1920 python -m motionkit.scenes --sheet out/scenes-v.png      # the same, laid out for phones
python -m motionkit.scenes --check                          # every ready scene, landscape and vertical
```

`examples/scene-tour/film.py` is the shortest worked example: five scenes, people on their anchors, each dial
eased up, framings cut.

## What a scene gives a film

```python
from motionkit import scenes
DESK = scenes.load('late-night-desk')
A = DESK.layout()                                   # anchors: A['seat'], A['screen'], A['person_h'] ...
scenes.frame(CAM, 0.0, DESK, 'wide')                # a camera key from the scene's framings
CAM.key(6.0, *DESK.framings()['insert'])            # or an eased move to another framing

def late(ctx, t):
    dial = C.smooth(C.lin(t, 0, 6))                 # how far things have gone, eased, never switched
    DESK.back(ctx, t, dial)                         # the place behind the cast
    person(ctx, *A['seat'], ...)                    # the film's own cast, on an anchor
    DESK.front(ctx, t, dial)                        # what stands in front of the cast (the desk top)
```

At this desk one call does all three, with the person seated and typing: `DESK.typist(ctx, t, dial, 'pop-iris')`.

- **Layers**: `back()` behind the cast, `front()` in front of it. Wrap either in `depth.layer` for parallax.
- **Anchors**: `layout()` gives named points and boxes for the current screen shape: where people stand or sit,
  where a screen's content goes, `person_h` (the height of a person standing there). Place things by name, never
  by eye.
- **Framings**: `framings()` gives camera keys (`wide`, `close`, and usually `medium` and `insert`), each kept
  inside the drawn place, for 16:9 and for 9:16. The scene offers framings; the shot chooses.
- **Dial**: one number, 0 to 1, for how far things have gone (tidy to wrecked, green to red, day to 3 AM). Ease it
  over four seconds or more to go all the way; nothing appears in one frame on the way, and nothing is caught half
  there at 0, 1/4, 1/2, 3/4 or 1, where films hold it.
- **Its own life**: every scene moves a little on its own (blinking lights, steam, blinds, a swaying plant), so a
  held shot never freezes. `--check` fails a scene that does not.
- **No words**: a scene never writes text. The film writes its own words into the scene's boxes, so one scene
  serves every language.
- **Colours**: scenes use brand colour names and a few place tones (`wall`, `floor`, `wood`, `metal`, `screen`,
  `glow`, `night`, `sky`, `alarm` ...). A tone the brand does not name is mixed from the brand's own colours
  (`motionkit/scenes.py`, `TONES`), so every scene takes on every style; name it in `brand.json` to choose it.

## The scenes

| Scene | Status | Good for |
|---|---|---|
| [late-night-desk](late-night-desk/scene.md) | ready | the problem, a confession, "it works on my machine" |
| [standup-circle](standup-circle/scene.md) | ready | a list of excuses, one line per person, a chorus by turns |
| [call-grid](call-grid/scene.md) | ready | remote work, "you are on mute", the same line from many faces |
| [meeting-room](meeting-room/scene.md) | ready | planning, architecture, the quick sync that never ends |
| [open-office](open-office/scene.md) | ready | establishing the team, gossip, the boss walking in |
| [coffee-kitchen](coffee-kitchen/scene.md) | ready | the break, small talk, a bridge that breathes |
| [on-call-bedroom](on-call-bedroom/scene.md) | ready | the 3 AM page, the cold open |
| [pitch-stage](pitch-stage/scene.md) | ready | demo day, the big promise, the demo that fails live |
| [launch-button](launch-button/scene.md) | ready | deploy on Friday, the release, the countdown; a real push button under a guard |
| [dashboard-wall](dashboard-wall/scene.md) | ready | launch numbers, growth, the outage; green and rising to red and falling |
| [investor-boardroom](investor-boardroom/scene.md) | ready | the funding round, runway |
| [keynote-stage](keynote-stage/scene.md) | ready | the announcement, hype, a tech-news headline |
| [cowork-cafe](cowork-cafe/scene.md) | ready | indie hacker, freelancer, the side project |
| [server-room](server-room/scene.md) | ready | an outage, scale, tension |
| [terminal](terminal/scene.md) | ready | the error message as the punchline, a deploy log |
| [phone-screen](phone-screen/scene.md) | ready | the notification, a chat with an AI, a permission prompt |
| [inside-the-computer](inside-the-computer/scene.md) | ready | how it works, an AI agent's world; a calm flow of packets to a jam |
| [ai-mascot-room](ai-mascot-room/scene.md) | ready | an AI as a character with a body of its own; asleep to every screen awake |
| [street-car](street-car/scene.md) | ready | the commute, the thing on the car |
| [road-trip](road-trip/scene.md) | ready | a journey, the commute, time passing; the world scrolls past the car |
| [city-street](city-street/scene.md) | ready | downtown, rush hour, the shop on the corner, waiting for the bus |
| [train-station](train-station/scene.md) | ready | the commute, a delay, the train that leaves without you; the train arrives and departs |
| [airport-apron](airport-apron/scene.md) | ready | a launch, a trip, a release that takes off; the plane rolls and climbs away |
| [junction-above](junction-above/scene.md) | ready | traffic as a system, queues, taking turns, a jam; a crossroads from the sky where every kind of vehicle queues at its light |
| [living-room](living-room/scene.md) | ready | the couch, a binge, the news on TV |
| [doorstep](doorstep/scene.md) | ready | the consequence arrives: the order that went wrong |
| [shop-shelf](shop-shelf/scene.md) | ready | prices, Black Friday, the queue |
| [service-counter](service-counter/scene.md) | ready | paperwork, approval, the stamp, waiting in line |
| [waiting-room](waiting-room/scene.md) | ready | a clinic, waiting for news, "take a number"; an empty room to every seat taken, the door that opens |
| [bus-ride](bus-ride/scene.md) | ready | the commute, strangers side by side, the stop you miss; the street slides past, morning to rush hour |
| [classroom](classroom/scene.md) | ready | a lesson, the explainer at the board, the hand that goes up; chairs up at dawn to a full board |
| [dinner-for-two](dinner-for-two/scene.md) | ready | a date, a proposal, two people talking it over; three courses and the bill, the room empties |
| [park](park/scene.md) | ready | two strangers on a bench, a break, the weather turning; a sunny afternoon to dusk in the rain |
| [beach](beach/scene.md) | ready | a holiday, a slow day, watching the sunset; the tide comes in and takes the sandcastle |
| [stairwell](stairwell/scene.md) | ready | moving day, coming home, the climb, the neighbour on the stairs; a three-quarter flight people really climb (`on_stairs`, a child too), boxes going up from morning to the evening light |
| [hallway](hallway/scene.md) | ready | leaving home, coming home, the trip, the keys you cannot find; a suitcase by the door to a week away, the post piling on the mat |
| [home-kitchen](home-kitchen/scene.md) | ready | breakfast, the morning rush, cooking, supper together; one day in one room, from the first kettle to supper for two |
| [supermarket](supermarket/scene.md) | ready | the weekly shop, prices going up, the checkout, a long shift; full shelves at opening to bare ones and the mop at closing |
| [laundromat](laundromat/scene.md) | ready | waiting, a Sunday chore, strangers side by side, time going round; the wash tumbling from opening to late night, one lost sock; `pair()` seats any two builds with no arm over a neighbour's |
| [library](library/scene.md) | ready | studying, exams, research, a quiet afternoon; a low winter sun across the reading room to the lamps alone at closing |
| [split-screen](split-screen/scene.md) | ready | expectation and reality, before and after |
| [timeline](timeline/scene.md) | ready | history, then and now; a ribbon of years that draws on behind a marker |
| [document](document/scene.md) | ready | terms of service, the fine print; one clause under the highlight, then the stamp |
| [map](map/scene.md) | ready | where it happens |
| [sky-space](sky-space/scene.md) | ready | scale, the big picture, the ending |

## Which scene for which moment

### Song sections

| Section | What the picture does | Scene and framing |
|---|---|---|
| Intro and hook | the world already in motion on frame 1 | the home scene, wide, dial already above 0 |
| Verse | tell the story, low density, one subject | story places (desk, street, doorstep), medium shots, cuts every 8 to 16 beats |
| Pre-chorus | raise the pressure | the same place, closer framings, dial rising |
| Chorus | the anchor the viewer recognises | the home scene every time, cuts every 2 to 4 beats, dial higher each chorus |
| Verse 2 | widen the story | a new place, the same characters |
| Bridge | break the pattern | an abstract stage (inside the computer, sky, split screen), a colour change, slower cuts |
| Final chorus | the payoff | the home scene at dial 1, the whole cast |
| Outro | breathe out | the opening wide again, calmer: a callback |

### Joke types

| Joke | Scene that sells it |
|---|---|
| Expectation and reality | split screen, or the same scene at dial 0 then at dial 1 |
| Escalation | one scene, its dial eased up on each repeat |
| The reveal | a close or insert framing, then a cut to wide on the punchline word |
| Rule of three | standup circle or call grid: three faces, the third one breaks the pattern |
| The punchline on screen | terminal or phone insert, the line lands on its word |
| Deadpan | a static wide where only one thing moves |
| Callback | an earlier scene and framing again, with one thing changed |

### Explainer beats

| Beat | Scene |
|---|---|
| The problem | late-night desk, or an everyday place going wrong |
| How it works | inside the computer, a cross-section |
| How much | dashboard wall |
| Where | map |
| When | timeline |
| Compared to | split screen |
| The rule or the catch | document |
| The conclusion | sky and space, or the home scene calm again |

The song-section pacing follows common music-video practice (a verse-chorus-bridge shot rotation and the split
of performance, story and atmosphere); "one idea per scene" is the first rule of explainer videos.

## Add or build a scene

1. Write `scenes/<name>/scene.md` (copy one): what it is good for, its moments, its dial, its framings.
2. To build it, write `scene.py` with `layout()`, `framings()`, `back()` and `front()`, each with a one-line
   docstring, drawn only with `look.*`, brand colour names and `scenes.tone()`. Lay it out for both screen shapes
   (`scenes.landscape()`), and list where people go in `STANDINS` so the sheet shows them in grey (`'stand'` on the feet, `'bust'`, or `('seated', scale)` / `('seated-l', scale)` / `('seated-r', scale)` on a seat top); a scene with seats gives `sit(name, build)` for the real cast.
3. Nothing in a scene switches at a number of the dial (`if d > 0.5` is a pop in the film):
   - one thing: `k = scenes.come(d, 0.5)` goes 0 to 1 over a short stretch there; `scenes.arrive(ctx, k, x, y, fn)`
     fades it in while it grows from its foot;
   - several: `for i, k in scenes.pieces(n, d)` brings n of them one after the other. Never `int(n * d)`;
   - a crowd of drops or specks: `vfx.rain`, `vfx.snow`, `amb.specks` take a fraction, `n=40 + 140 * d`;
   - goods and books on a shelf (`props.shelf_unit`, `props.bookshelf`) sink and rise by themselves;
   - a speed: never `t * (1 + d)`. A minute into the film, turning the dial would move that thing by a minute. Mix two
     motions of fixed speed: `C.mix(f(t), f(2 * t), d)`;
   - a random choice (which seat, which window) is made from a fixed list, never from a number that the dial changes;
   - something that lands on purpose (a stamp): name its dial in `HITS = (0.8,)`.
   `--check` turns every dial and measures all of this.
   Take what every place shares from the kit, so all places look like one world: `extras.stander` and `extras.sitter`
   for people in the background, `amb.cloud` and `amb.crescent`, `scenes.tone('sky')` with `scenes.deep_sky(k)`,
   `scenes.hour(h)` for an evening (day, gold, dusk, night), `lit=` and `buildings.at_night` for what stands outside in
   it, and `props.window` for a view. `--check` also reads the scene's code for a sky mixed with a warm colour and for
   things timed by hand (`clamp(d * 3 - i)`).
4. Look at its sheet in two brands and both shapes, run `--check`, then set `status: ready` and add its row above.
