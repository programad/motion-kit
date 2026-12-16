---
name: Linocut
status: built
good_for: folk tales, food and markets, festivals, community and campaign films, a seasonal greeting
mood: bold, hand-printed, a little rough
brand: styles/linocut/brand.json
preview: docs/img/style-linocut.jpg
---
A relief print: every shape is a block of colour printed a little off its black key line, the line is cut with a knife in short straight facets, shading is carved as a comb of tapering cuts, and the ink is salted with bare paper.

- **Palette**: the paper and a few inks: carbon black `ink`, red oxide `primary`, deep teal `secondary`, ochre `accent`, sage `soft`, on unbleached `bg`. Every colour is one more block to cut, so keep to these.
- **Line**: `"manner": "lino"`. A black key line (`key` 4 px) whose curves are short straight cuts (`facet` 22 px). Each colour slips off it by `slip` 2.5 px, every ink in its own direction. Mid-size shapes get a comb of cuts (`cut` 8 px apart) in ink on their lower right; black shapes get the same comb carved out in paper on their upper left; large grounds keep the ridges a gouge leaves. Display type is the colour over a black key printed off to the lower right, with a highlight carved inside the letters.
- **Type**: Archivo Black for display, Barlow Condensed SemiBold for text (both OFL). `hand.text` 0.5 gives letters a slightly cut edge.
- **Texture**: `finish`: `relief` (specks of bare paper in every mass of ink, more of them in the broad bands a roller leaves; type and thin lines keep their ink; `wear` 0.5, `lap` 0.5), paper 0.09, grain 0.012. Nothing boils: a print holds still.
- **Motion**: cuts and holds. Things arrive as whole blocks (a slide, a stamp down with a small settle); a second colour can print over the first as a wipe. On twos or threes suits it.
- **Watch for**: the specks are strong on a large black ground; for a film that lives on a dark screen lower `wear` to 0.3. A comb needs room: keep words off coloured pills under 60 px high. People drawn with `look.character` are cut like everything else: each part a block off a black key line, with its comb and its specks; a bare `figure.person` keeps its flat colours.
