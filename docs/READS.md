# One read at a time

A read is one thing the viewer needs to understand. The hand may move fast. Give the viewer time to notice where the needle stops before asking them to read the next signal.

Add an optional list to the film module. Use seconds from the beginning of the film. Start a read after the movement lands. Aim the eye first with a glance, light or camera move.

```python
READS = [
    (0.25, "the hand reaches the switch", "medium"),
    (1.00, "the needle stops at zero", "small", "dial"),
    (2.00, "the room goes dark", "big"),
]
```

The first shot in this example ends at 2 seconds. The final entry belongs to the next shot. An untagged entry checks the timing of the idea. The optional fourth value names a box recorded by `core.log_box` or text. Give the target a unique tag. Several boxes with the same tag form one bounding box.

| How easy the meaning is to see | Starting hold |
| --- | --- |
| Big change in the whole scene | 0.50 s |
| Medium subject | 0.75 s |
| Small, distant or subtle detail | 1.00 s |

These are provisional editing choices. Tune them after review on an approved film. A tagged subject with less than 1% of the frame visible at the start gets the full second. At least half the subject must stay in view and its centre must stay within three canvas pixels of its starting point during the hold. The trace samples roughly 15 times a second. Brief gaps, occlusion and actual comprehension still need human review.

Place reads in viewing order. The next read can begin exactly when the hold ends. If it begins earlier, delay it or move the first read forward in the shot. A shot must contain the full hold even when the next shot shows the same subject.

```sh
python -m motionkit.expect film.py --check
python -m motionkit.render film.py --check --jobs 1
python -m motionkit.render film.py --sheet out/sheet.png
```

The standard contact sheet prints each time, size and meaning below its shot. Keep descriptions short enough to read on a phone. A strip requested with `--frames` stays focused on individual moments. Films without `READS` keep the same checks and sheet layout.
