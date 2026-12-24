# Styles

Every look the kit can make, one folder each. The `make-video` skill offers them; `python -m motionkit.styles`
lists them. A style is **ready** when a film made in it was approved, **built** when the kit draws it today (its
tokens, its drawing manner, its finish and a sample sheet are in the repo) but no film in it was approved yet, and
a **recipe** when it is written down and the first film in it still has to build its manner and finish.

Every built style has a sample sheet: the same two style frames, four people (drawn in the look by `look.character`)
and six ready scenes, drawn at full size with the style's manner and finish (`python -m motionkit.styles --sheet out/sheet.jpg <name>`; `--frame out/one.png <name>
--shot 3` for one picture at 1920x1080; `python -m motionkit.styles --check` checks every brand). All the sheets on one
page: [docs/STYLES.md](../docs/STYLES.md) (`python -m motionkit.styles --gallery docs/STYLES.md` writes it). Its style page
says palette, line, type, texture, motion and what to watch for.

| Style | Status | Good for |
|---|---|---|
| [sticker](sticker/style.md) | ready | product promos, friendly explainers, app screens |
| [midnight-pop](midnight-pop/style.md) | ready | songs, bold statements, startup and internet humour |
| [lit-cartoon](lit-cartoon/style.md) | ready | stories with characters and places, music videos |
| [flat-vector](flat-vector/style.md) | ready | explainers, onboarding, story music videos (flat, no shadow) |
| [code-terminal](code-terminal/style.md) | built | developer tools, release notes, error stories, songs about code |
| [marker-whiteboard](marker-whiteboard/style.md) | built | explainers, lessons, product walkthroughs |
| [chalkboard](chalkboard/style.md) | built | lessons, recipes, menus, origin stories |
| [pixel-art](pixel-art/style.md) | built | game launches, retro jokes, chiptune songs |
| [future-interface](future-interface/style.md) | built | tech products, data, AI, dashboards |
| [blueprint](blueprint/style.md) | built | how it is built, architecture, plans |
| [paper-cutout](paper-cutout/style.md) | built | explainers, children's stories, public-interest films |
| [watercolour](watercolour/style.md) | built | gentle stories, wellbeing, travel, food |
| [crayon](crayon/style.md) | built | children's content, family stories, playful promos |
| [glass](glass/style.md) | built | SaaS launches, app promos, keynote openers |
| [vintage-print](vintage-print/style.md) | built | heritage brands, history, food, crafts |
| [engraving](engraving/style.md) | built | history, finance, institutions, a mock-serious joke |
| [film-noir](film-noir/style.md) | built | mysteries, post-mortems, confessions |
| [one-bit](one-bit/style.md) | built | nostalgia, computing history, lo-fi jokes |
| [worn-tape](worn-tape/style.md) | built | throwbacks, music, found-footage jokes |
| [duotone-poster](duotone-poster/style.md) | built | music, events, campaigns, opening titles |
| [newsprint](newsprint/style.md) | built | news parodies, announcements, satire |
| [soft-3d](soft-3d/style.md) | built | toys, kids, playful consumer products |
| [neon-sign](neon-sign/style.md) | built | night life, music, a single big word |
| [stained-glass](stained-glass/style.md) | built | legends, holidays, origin myths |
| [notebook-sketch](notebook-sketch/style.md) | built | study notes, founder diaries, to-do humour |
| [memphis-pop](memphis-pop/style.md) | built | launches, sales, upbeat songs |
| [neo-brutal](neo-brutal/style.md) | built | developer products, changelogs, statements |
| [bauhaus](bauhaus/style.md) | built | design stories, education, title sequences |
| [swiss-poster](swiss-poster/style.md) | built | corporate statements, typography-led films |
| [kawaii](kawaii/style.md) | built | cute mascots, self-care, gentle onboarding |
| [ink-wash](ink-wash/style.md) | built | reflective pieces, poetry, a quiet ending |
| [grainy-gradient](grainy-gradient/style.md) | built | brand films, app and wellness promos, title cards |
| [art-deco](art-deco/style.md) | built | luxury, premieres, gala openers, a grand title card |
| [retro-rainbow](retro-rainbow/style.md) | built | feel-good songs, food, travel, throwback jokes |
| [typed-characters](typed-characters/style.md) | built | hacker jokes, developer songs, a glitch or dream sequence |
| [cross-stitch](cross-stitch/style.md) | built | home and craft, holiday greetings, a proverb, folk songs |
| [silent-film](silent-film/style.md) | built | slapstick, stories told with title cards, flashbacks |
| [mosaic](mosaic/style.md) | built | travel, history, food, a word revealed tile by tile |
| [led-board](led-board/style.md) | built | scores, countdowns, concerts, big announcements |
| [heat-camera](heat-camera/style.md) | built | energy, servers running hot, science explainers |
| [night-vision](night-vision/style.md) | built | night scenes, on-call stories, found-footage moments |
| [letterpress](letterpress/style.md) | built | invitations, premium brands, a quiet title, credits |
| [street-stencil](street-stencil/style.md) | built | manifestos, music, street brands, slogans |
| [vaporwave](vaporwave/style.md) | built | internet nostalgia, lo-fi music, dream sequences |
| [kraft-paper](kraft-paper/style.md) | built | coffee and food, small shops, handmade products |
| [shadow-theatre](shadow-theatre/style.md) | built | fables, legends, bedtime stories, an ending |
| [editorial-line](editorial-line/style.md) | built | essays, magazine-style explainers, calm brand films |
| [photocopy-zine](photocopy-zine/style.md) | built | punk and indie music, rants, gig posters |
| [gold-foil](gold-foil/style.md) | built | awards, year-in-review, milestones, premium launches |
| [x-ray](x-ray/style.md) | built | looking inside things, audits, debugging stories |
| [terrazzo](terrazzo/style.md) | built | interiors, lifestyle, cafes, friendly product films |
| [woodblock](woodblock/style.md) | built | travel, seasons, nature, calm narrated stories |
| [felt-craft](felt-craft/style.md) | built | children's stories, holiday cards, cosy brands |
| [vector-arcade](vector-arcade/style.md) | built | retro game jokes, space, synth music, countdowns |
| [pastel-on-black](pastel-on-black/style.md) | built | night stories, lullabies, dreams, gentle songs |
| [low-poly](low-poly/style.md) | built | games, maps and travel, landscapes, abstract openers |
| [knitted](knitted/style.md) | built | winter holidays, greetings, end-of-year messages |
| [toy-bricks](toy-bricks/style.md) | built | building and making, step-by-step explainers |
| [pointillist](pointillist/style.md) | built | parks and seasons, art stories, nostalgic songs |
| [glitch](glitch/style.md) | built | outage and bug stories, security, electronic music |
| [cyanotype](cyanotype/style.md) | built | botany and science, archives, calm documentaries |
| [instant-photo](instant-photo/style.md) | built | memories, travel diaries, a recap of the year |
| [handheld-green](handheld-green/style.md) | built | game nostalgia, chiptune songs, 8-bit recaps |
| [teletext](teletext/style.md) | built | news and weather parodies, TV nostalgia |
| [wayfinding](wayfinding/style.md) | built | how-to and safety films, onboarding steps |
| [editorial-chart](editorial-chart/style.md) | built | data stories, comparisons with a source, explainers |
| [patent-drawing](patent-drawing/style.md) | built | inventions, how a thing works, a mock-serious product story |
| [transit-map](transit-map/style.md) | built | a process, a journey, a system: how the parts connect |
| [paper-diorama](paper-diorama/style.md) | built | nature, theatre, tactile explainers, pop-up pages |
| [pastel-candy](pastel-candy/style.md) | built | sweets, self-care, family news, soft app promos |
| [scandi-minimal](scandi-minimal/style.md) | built | interiors, sustainability, calm product films |
| [linocut](linocut/style.md) | built | folk tales, food and markets, festivals, community films |
| [torn-collage](torn-collage/style.md) | built | essays, culture and fashion, a scrapbook recap |
| [isometric-blocks](isometric-blocks/style.md) | built | how a system works, architecture, infrastructure |
| [airbrush-chrome](airbrush-chrome/style.md) | built | cars, arcade nostalgia, rock and synth music, a loud title |
| [gouache-storybook](gouache-storybook/style.md) | built | children's stories, fables, gentle brand stories |
| [synthwave-80s](synthwave-80s/style.md) | built | music, retro launches, night drives, anything that wants neon |
| [comic-panel](comic-panel/style.md) | built | music videos with a story, a chain of disasters, a reveal |
| [charcoal-sketch](charcoal-sketch/style.md) | built | history and biography, a quiet personal story, a memory |
| [claymation](claymation/style.md) | built | children and families, food, a friendly how-to, a greeting |

## Add a style

1. Describe it in words, and gather what defines it: a palette, two open-licence fonts, the way shapes are drawn
   (outline, shading, light), what lies over the frame (grain, glow, scanlines, halftone), how things move.
2. Draw 3 style frames of the same scene (a title, a character, a card with text) and pick one.
3. Build it in the kit's three layers, all named in its `brand.json`: the tokens (colours, fonts, radius), the
   drawing manner (`"manner"`: a name from `motionkit/manners.py`, where a new one is a few functions with the
   signatures of `look.block`, `look.title` and `look.backdrop`; `"manner_opts"` for its numbers) and the finish
   (`"finish"`: steps from `motionkit/finish.py` and `motionkit/fx.py`; a film applies them with
   `def post(fr, t): return finish.apply(fr, t)`). Anything new goes into `motionkit/` with a one-line description.
   Fonts are open-licence files in the style's `fonts/` with their licence text beside them.
4. Draw its sample sheet, look at it at full size, and save it as `docs/img/style-<name>.jpg` (the `preview`).
5. Write `styles/<name>/style.md` (copy a built one) with `status: built`, its brand file and its preview, and add
   its row above. It becomes `ready`, with an example film, when the first film made in it is approved.

A recipe becomes built the same way (steps 2 to 5), by a film or on its own.
