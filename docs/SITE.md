# The demo site

https://programad.github.io/motion-kit/ shows every demo the kit has made, moving and still, sorted by style
(the looks in `styles/`) and by kind of video (promo, music video, template, people, places, motion craft).
It is a plain page: `site/index.html`, `site/app.js`, `site/player.js`, `site/style.css`, and one list,
`site/demos.json`. The hero plays a muted reel cut from every film; then come the films, the study sheets (stills)
with their filters, and a wall of every style.

## The player

Films play in our own player (`site/player.js`), not the browser's: the owner asked that starting one film stops
every other. The rule holds for the whole page: a film that starts pauses every other film, every hover peek and the
hero reel. With a mouse, hovering over a film plays a muted peek from its poster frame; a click plays it from the
start with sound. Keys on a focused film: space or k plays and pauses, arrows or j and l skip 5 s, m mutes, f goes
full screen. Any video added to the page goes through `Player`, never a bare `<video controls>`.

## Where things live

| What | Where |
|---|---|
| the list of demos | `site/demos.json`: one entry per demo, and the kinds of video (`situations`) |
| the styles | made from the front matter of `styles/*/style.md` by `tools/build_site.py`: a new style folder shows up on the site by itself, as a recipe until its first film is approved |
| figure sheets and other stills | `site/img/` (jpg, about 1600 px wide at most); the build makes a 640 px copy of each in `thumbs/` for the grids |
| contact sheets | `docs/img/`, served as `img/docs/` (the same pictures as the README) |
| videos | assets of the [`demos` release](https://github.com/programad/motion-kit/releases/tag/demos), never in git |

The workflow `.github/workflows/pages.yml` builds the site when it is started by hand
(`gh workflow run pages.yml --ref main`): it downloads the `demos` release's videos into the site and publishes it on
GitHub Pages. Start it after a push that touches `site/`, `styles/` or `docs/img/`, and after a video is replaced. A
change of the release also starts an old copy of the workflow, the one stored with the `demos` tag; it stops at
"ffprobe" and publishes nothing, so ignore that red run.

## Add a demo

1. Render the film (it has a music bed, `BED = ...`, like every demo) and make a web copy: H.264, under 10 MB,
   `+faststart`:
   `ffmpeg -i out/film-small.mp4 -c copy -movflags +faststart out/<id>.mp4`
2. Upload it to the release: `gh release upload demos out/<id>.mp4` (same name again: add `--clobber`).
3. Pick its poster frame: `python3 tools/build_site.py --poster out/<id>.mp4 out/poster.jpg --at 12.5`, look at
   it, and put the second in the entry as `poster_at` (the site takes the poster from the video itself). The hover
   peek and the hero reel start there too; `reel_at` sets another second for the hero reel only.
4. Add the entry to `site/demos.json`: `id`, `title`, `kind` (`video` or `still`), `style` (a folder name in
   `styles/`, or `plain`), `situations`, `video` and `poster_at` (or `image` for a still), `blurb`, `source`
   (the example's folder). A new kind of video goes into `situations` first.
5. `python3 tools/build_site.py --videos out/` checks every entry and builds `_site/`; open `_site/index.html`
   through a local server (`python3 -m http.server -d _site`) and look at it on a phone width too.
6. Commit `site/` (never the video), push, and start the workflow: `gh workflow run pages.yml --ref main`.

A style that becomes ready gets its demos here in the same change that flips its `status`. Names of real channels,
studios or brands never appear on the site, in a style's name or in a blurb: a look is described by what it does.
