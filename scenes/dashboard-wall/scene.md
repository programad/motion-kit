---
name: Dashboard wall
status: ready
anchors: big, chart, headline, delta, tip, screen_1 .. screen_4, value_1 .. value_4, alarm, watcher_1, watcher_2, operator, person_h, floor, beacon
preview: docs/img/scenes.jpg
group: startup
good_for: launch numbers, growth, the outage, "to the moon", the morning after
moments: chorus of a hype song, the how-much beat, the moment the numbers turn
dial: green and rising to red and falling: the big line bends over and falls, the bars drop, the gauge swings into its last zone, the status screen takes the alarm tone and the room's light follows
framings: wide (the room), medium (16:9 the wall; 9:16 the people under it), close (the big chart where it turns), insert (the status screen)
---
A control room at night: a wall of five screens (a big line chart, bars, shares with a ranking, a gauge, a status
board), a ledge with a strip of light under it, a glossy floor that carries the screens' colour, an operator's
console with two monitors and a chair. The charts are the kit's own (`data.line_chart`, `widgets.bars`,
`data.donut`, `data.hbars`, `data.gauge`, `data.ring`, `data.sparkline`). The film writes its numbers into
`headline` and `delta` on the big screen and `value_1` to `value_4` on the small ones (boxes; stand-in bars sit there
until `blank=True` or `blank=('headline', 'value_2')`), or takes a whole screen: `blank=('big',)` or
`('screen_3',)` leaves that face lit and empty for the film's own chart (`big`, `chart`, `screen_i` are boxes; `tip`
is the end of the big line at dial 0). People: `watcher_1` and `watcher_2` stand on the floor with their backs to
the camera (feet), `operator` sits at the console (the bottom of the chest; the chair's back is drawn over them in
`front()`). The wall turns screen by screen, not all at once: the big line from 0.1, the gauge from 0.15, the bars
from 0.2, the shares from 0.3, the status board's lamps from 0.3 and its alarm from 0.5; the room's light follows
from 0.3 and a beacon under the ceiling turns from 0.6. `DW.trouble(dial)` is how far the news has turned. The ok
and alarm colours are `scenes.tone('ok')` and `tone('alarm')`, so a brand can name its own.
