---
name: Map
status: ready
anchors: region_1, region_2, region_3, region_4, region_5, region_6, region_7, legend, sea, person_h
preview: docs/img/scenes.jpg
group: stage
good_for: where it happens, spread, regions
moments: the where beat
dial: empty to filled: the regions take colour one after the other, each from its middle, and a pin lands on each
framings: wide, close (one region), coast (the sea and the shore)
---
A flat map of an invented island in seven regions on a quiet sea, with a blank legend card, a compass with no
letters and a small boat. It is no real country: use it for "where" and "how far it spread" without pointing at a
place. The film puts marks and numbers on `region_1` to `region_7` (the middle of each region) and words on `legend`
(a box). The dial fills the regions in order. Options: `values` (a list of seven numbers 0..1, one per region,
instead of the dial), `order` (the order they fill in), `pins=False`, `cols` (brand colour names to cycle).
`region(i)` returns a region's outline for the film's own highlight.
