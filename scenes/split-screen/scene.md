---
name: Split screen
status: ready
anchors: left, right, seam, tag_left, tag_right; clip_left(ctx, dial), clip_right(ctx, dial)
example: examples/scene-tour
preview: docs/img/scenes.jpg
group: stage
good_for: expectation and reality, before and after, us and them
moments: any joke built on a contrast, a verse that compares
dial: the seam slides from one side to the other
framings: wide (both sides), close (left half), insert (right half)
---
Two halves with a slanted seam. `clip_left(ctx)` and `clip_right(ctx)` draw the film's content into each half; `dial` moves the seam.
