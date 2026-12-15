---
name: Document as landscape
status: ready
anchors: page, title, clause, line_h, margin, fine_print, signature, stamp, stamp_rot, note, lamp
preview: docs/img/scenes.jpg
group: stage
good_for: terms of service, the fine print, the one clause, the contract nobody read
moments: the rule or the catch, the reveal of the small print
dial: daylight on a desk to one lamp on one clause: a highlight sweeps over it line by line, the margin gets a mark, then a rubber stamp comes off its pad and lands by the signature
framings: wide (the desk), medium (the head of the page), close (the one clause), insert (the signature and the stamp)
---
A page seen from straight above, big enough to be the landscape of the shot: a letterhead, a title, numbered
clauses as bars of words, a ruled margin with punched holes, a list, fine print, a signature line and a date. It lies
on a blotter on a wooden desk with a folder and two loose sheets under it, a sticky note, a mug, a pen, an ink pad
with its stamp and a desk lamp. The film writes into `clause` (a box; `line_h` is one row) over the stand-in bars
(`blank=('clause',)` leaves them out; `rows` and `last` shape them), into `title`, on `note`, and on the stamp's mark
with `with DOC.on_stamp(ctx) as box:` (the mark is tilted; the box is level inside it, and `stamp_k(dial)` says when
it is on the page: from 0.8). Options: `signed` 0..1 draws a signature on the line, `stamp_col` names the ink,
`tool=False` with `mark` 0..1 lets the film press its own stamp. The dial: the highlight covers the clause from 0.08
to 0.5, the daylight is gone by 0.6 and the lamp is the only light, the stamp hits at 0.8 and is back on its pad at
1. No people: the page is the place. Its props (lamp, pen, mug, sticky pad, ink pad and stamp, paper clip) are drawn
in the scene.
