# Plan the timing of one shot

Use this optional tool after a [read check](READS.md) flags an overlap or a short hold. It needs only Python 3.10 or newer in the kit checkout. You choose how long each idea needs, which beats can move, and how far. Nothing writes to a film, changes its checks, or calls a service.

## Keep two reveals still

A 3.5 second shot at 24 fps has 84 frames. The two reveals start at frames 36 and 72. A hand movement and a reaction need to stay 36 frames apart. In the draft each of those beats overlaps a reveal by six frames.

```python
from motionkit.readplan import Read, suggest

beats = [
    Read(24, 18, (0, 30), "pair"),    # A, hand movement
    Read(36, 18),                     # B, locked reveal
    Read(60, 18, (36, 66), "pair"),   # C, reaction
    Read(72, 12),                     # D, locked reveal
]
plan = suggest(beats, cut=84)
assert plan.optimal and plan.starts == (18, 36, 54, 72)
```

Move the two linked beats six frames earlier. Starting A as early as possible would put C on top of B. The cut and both reveals stay in place.

## Choose the allowed edits

- Use whole frames from the start of one shot, in the order the viewer needs to read the ideas. Frame zero is the first visible frame. The cut is the first excluded frame.
- Each read gives the draft start, a positive hold in frames, an optional inclusive window of allowed starts, and an optional link name. A missing window locks the read. Giving two reads the same link keeps the distance between them fixed. Locking one locks the entire link.
- A hold covers the frames from its start up to, but excluding, start plus hold. A read can begin on the exact frame where the last hold ends. Treat actions that convey a single meaning together as one read.
- At fractional rates use the delivery rate as a fraction. Round a minimum duration up to the next whole frame. At 24000/1001 fps a three-quarter-second hold takes 18 frames. Round permitted windows inward and keep the actual cut locked. Recheck at every export rate.
- For a tagged target, check its size at the proposed time. A tiny target can require the longer hold in [the existing check](READS.md). If visibility, framing or the subject changes, adjust the hold or window and plan again.

## Read the suggestion

A plan lists the proposed starts in the same order as the input. Movement is the total absolute change in frames across all reads. An optimal plan minimizes that total and breaks ties by choosing the earliest list of starts. An already valid shot stays unchanged.

The planner first proves whether the holds fit. It then examines up to 32,768 candidate extensions by default. A zero budget requests a quick feasible placement. If the search runs out of budget, a plan marked `optimal=False` still honors all constraints and may move beats farther than necessary. `None` means the constraints conflict. Revisit the allowed windows, the meaning of a link or the cut before shortening a hold.

Review a suggestion against the action, sound and protected reveals. A timing calculation cannot judge comprehension. Change the actual shot and its declared reads together only after choosing an edit. Run the usual [film checks and contact sheet review](READS.md).
