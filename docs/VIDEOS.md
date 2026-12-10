# Video catalog

Every demo video the kit has made: what it is, why it exists, where it is published and where its source lives.
The list of record is `site/demos.json` (it also drives the [demo site](SITE.md)). This page adds the
workflow around it.

## The demo videos

Purpose of every demo: show what the kit can do for one kind of video (a promo, a music video, a template, people,
places, motion craft), and give a reader a working example to copy. Each one plays in the README and on the demo
site, and every one has a light, low music bed.

| Demo | Source | Length | What it shows | Release asset |
| --- | --- | --- | --- | --- |
| Kerfuffle | `examples/kerfuffle` | 54 s | A promo ad for a made-up app: outlined stickers, hard shadows, a voice-over and a music bed. | `kerfuffle.mp4` |
| One User | `examples/one-user` | 3 min | A song video: no outlines, coloured offset shadows, 35 shots and lyrics that move every line. | `one-user.mp4` |
| There's a Goat on My Car | `examples/goat-on-my-car` | 2 min 20 s | A polka drawn as shaded, lit shapes, with a sky that runs from dawn to night and comic panels. | `goat-on-my-car.mp4` |
| Thank you, Moss & Mallow | `examples/thank-you` | 15 s | A template: one 15 s thank-you, one version per row of a spreadsheet. This row has a logo. | `thank-you-1.mp4` |
| Thank you, Night Owl Chess Club | `examples/thank-you` | 15 s | The same template, another row: a new colour, and initials where there is no logo. | `thank-you-2.mp4` |
| Thank you, Lisbon Pickleball Pals | `examples/thank-you` | 15 s | A third row: a small community, a short chart, a warm colour. | `thank-you-3.mp4` |
| Alive, not animated | `examples/kit-tour` |  | One shot for each thing that makes a picture feel alive: ambient motion, a hand-drawn line, acting, depth, a finish. | `kit-tour.mp4` |
| Emotion reel | `examples/emotion-reel` |  | Every expression of the figure kit, named on screen, acted by pairs from the cast. | `emotion-reel.mp4` |
| Scene tour | `examples/scene-tour` |  | Five places from the scene library, each with people on its anchors and its dial eased from calm to chaos. | `scene-tour.mp4` |

Stills (contact sheets, cast sheets, figure sheets) are listed in `site/demos.json` too. They live in `site/img/`
and `docs/img/`.

## Where video files live

1. **While a demo is being made:** on disk, in the example's `out/` folder. `out/` is never committed.
2. **When a demo is final:** a web copy (H.264, under 10 MB, `+faststart`) is uploaded as an asset of the
   [`demos` release](https://github.com/programad/motion-kit/releases/tag/demos) and as a GitHub attachment for the
   README. Video files never go into git. Its entry goes into `site/demos.json` with a `blurb` that says what it
   shows (see [SITE.md](SITE.md), "Add a demo").
3. **The full-resolution master** is kept outside this repository, in the maintainer's own storage. Once that copy is
   verified (same size), the local `out/` renders can be deleted. The demo can always be rendered again from its
   example folder.
4. **When a demo is replaced**, upload the new web copy under the same name (`--clobber`), update its entry, and
   delete the old local renders.

## Posting

Demos are published only as release assets, README attachments and the demo site. Nothing is posted to a video
platform from this repository.
