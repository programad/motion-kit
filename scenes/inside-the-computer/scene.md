---
name: Inside the computer
status: ready
anchors: junction, chip, memory, lane_in, lane_out, lane_stop, packet
preview: docs/img/scenes.jpg
group: machine
good_for: how it works, packets and pipes, an AI agent's world
moments: bridge (the pattern breaks), the how-it-works beat
dial: a calm flow to a jam: packets queue bumper to bumper at the junction, the lanes under them and the junction's light turn to the alarm tone, almost nothing comes out the far side
framings: wide (the board), medium (the junction and the big chip), close on one junction (and its queues), insert (the big chip's blank plate)
---
A circuit board seen from straight above: a landscape of chips, traces and packets. A three-lane bus from the edge
of the board and a two-lane bus from the memory chips meet at the junction (a switch with a status light and a
buffer gauge on its lid) and go on to a big chip with a blank plate, and off the board; capacitors, status lamps,
and a fan turning over one corner. Packets run the lanes and pass under the junction's lid. The dial is the jam:
the queue grows back from the junction along every lane that comes in, creeping in stops and starts, and the
stretch it stands on turns to the alarm tone. The middle lane of the main bus is kept free, marked with arrowheads,
for the film's own packet: `lane(u)` gives (x, y, heading) along it (0 where it comes into the picture,
`lane_stop` at the junction, 1 at the big chip's pin) and `packet(ctx, x, y, heading, col)` draws one like the
scene's. The film writes a label on `chip` (the blank plate, the `insert` framing) or `memory`, and points at
`junction`. The dial moves no clock, only where the queue ends, so it can be eased at any second of a shot: ease
it up over six seconds or more (faster, and the packets rush to fill the queue), and pass `clearing=True` while it
eases back down, so the queue drains forward. `flow(t, dial)` lists every packet drawn; `problems()` checks that
none runs backwards, jumps or overlaps, and `selftest()` that the check catches both mistakes above:
`python -c "from motionkit import scenes; s = scenes.load('inside-the-computer'); print(s.problems(), s.selftest())"`
prints `[] []`. Options: `packets=False` (the board alone), `clearing=True`.
