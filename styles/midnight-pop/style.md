---
name: Midnight pop
status: ready
good_for: songs, bold statements, startup and internet humour
mood: loud, late-night, self-mocking
example: examples/one-user
brand: examples/one-user/brand.json
preview: docs/img/one-user.jpg
---
A dark violet night, no outlines, shadows offset in hot pink, a faint grid. Heavy display type (Archivo Black)
with a marker hand (Permanent Marker) for notes. Big lyric blocks that change place every line.

- **Tokens**: `bg` near-black violet, hot pink `primary`, cyan `secondary`, acid yellow `accent`. `outline: 0`,
  `shadow: [10, 10]`, `shadow_color: primary`, `pattern: grid`.
- **Manner**: `motionkit/look.py` with outlines off: the coloured shadow does the work. The shadow is this look's
  opt-in finish: for a flat version set `shadow: [0, 0]` and put lyrics on strips (`lyrics` `style='band'`).
- **Finish**: light grain.
- **Motion**: lyrics as `lyrics.Block` (slam, drop, rise...), camera punch and shake on the punchlines.
