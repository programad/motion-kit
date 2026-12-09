---
name: Video call grid
status: ready
anchors: tile0..tile5, face0..face5, toolbar, person_h; camera_on(i, dial), clip_tile(ctx, i)
example: examples/scene-tour
preview: docs/img/scenes.jpg
group: team
good_for: remote work, "you are on mute", the same line from many faces, a vertical chorus
moments: chorus, a roll call, a punchline from the one tile that misbehaves
dial: everyone on camera to cameras off, muted, one tile frozen
framings: wide (the whole grid), close (one tile), insert (the toolbar)
---
A call window filled by tiles, each a small room of its own. The film draws a person in each `tile<i>` (`face<i>` is the middle of the bust's lower edge; clip with `clip_tile`); `speaker=i` rings the tile that talks.
