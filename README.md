# Motion graphics starter

Promo videos, ads, explainers and music videos that are **drawn entirely in code**. You describe the video,
Claude writes Python that draws every frame, ffmpeg encodes it. No video-generation models and no timeline
editor: a render costs nothing, comes out the same every time, and the text is always sharp.

There are two ways to use this repo.

1. **Build your own generator from scratch, in any visual style.** Follow the ten prompts in
   [docs/PROMPTS.md](docs/PROMPTS.md). This is the point of the repo: the prompts and their order.
2. **Start from the sample kit.** Clone, restyle one JSON file, write your film.

## What is inside

| Path | What it is |
|---|---|
| [docs/PROMPTS.md](docs/PROMPTS.md) | the sequence of prompts that gets Claude to build a generator like this one |
| [docs/AUDIO.md](docs/AUDIO.md) | narration and music: ElevenLabs, fal.ai, Suno, word timings, beats |
| [docs/RULES.md](docs/RULES.md) | the rules the kit enforces, and which ones are checks in code |
| `motionkit/` | the sample engine: drawing, type, brand tokens, camera, moving lyrics, timing, checks, renderer |
| `examples/kerfuffle/` | a 54 s promo ad for a made-up product: voice-over, music bed, sound effects |
| `examples/one-user/` | a 3 minute song video with moving lyrics, in a completely different look |
| `examples/goat-on-my-car/` | a 2 min 20 s song video led by pictures: an acting goat, a street, a sky from dawn to night |
| `examples/blank/` | the smallest film that renders. Copy it to start yours |
| `CLAUDE.md` | the standing rules Claude follows when it works in this repo |

All three run on the same engine. What differs is `brand.json`, the cast, and how each film chooses to draw:
the first two use the kit's outlined look (`look.py`), the third brings shaded shapes and lettering of its own.

**Kerfuffle** (promo ad): every shot, one frame each

![Kerfuffle contact sheet](docs/img/kerfuffle.jpg)

**One User** (song video): every shot, one frame each

![One User contact sheet](docs/img/one-user.jpg)

**There's a Goat on My Car** (song video): every shot, one frame each

![Goat on My Car contact sheet](docs/img/goat-on-my-car.jpg)

## Quick start

You need Python 3.10 or newer, ffmpeg, and the cairo library.

```
# macOS:          brew install cairo pkg-config ffmpeg
# Debian/Ubuntu:  sudo apt install libcairo2-dev pkg-config python3-dev ffmpeg
pip install -r requirements.txt

python -m motionkit.render examples/kerfuffle/promo.py --sheet out/sheet.png     # look first: one frame per shot
python -m motionkit.render examples/kerfuffle/promo.py --check                   # the checks alone
python -m motionkit.render examples/kerfuffle/promo.py --out out/promo.mp4 --max-mb 28
```

The last line runs the checks, renders the 1920x1080 master, and writes a second copy under 28 MB. The promo
takes about three minutes on four cores; a song video about ten.

## A film is one file

```python
from motionkit import core as C, look, style
from motionkit.timing import Track

S = style.load('brand.json')                    # every colour and font
TRACK = T = Track.load('timing')                # when each word is said, where the beats are
DUR = 12.0
AUDIO = 'audio/voice.mp3'

def hello(ctx, t):
    look.backdrop(ctx, t)                                       # the brand's drifting backdrop
    k = C.land(t, T.at('hello'))                                # 0 -> 1, arriving ON the word
    with C.at(ctx, C.W / 2, 540, scale=k):
        look.title(ctx, 'HELLO', 0, 80, 220, 'primary')

cut = T.beat_near(T.at('and now'))                              # cuts sit on beats
SHOTS = [(0.0, cut, hello), (cut, DUR, next_shot)]
```

## Make it yours

1. Copy `examples/blank/` to a new folder.
2. Edit `brand.json`: your colours, fonts (`.ttf` files beside it), outline, shadow, corner radius, texture.
3. Ask Claude for your cast and props in a `cast.py` with a review sheet (prompt 5).
4. Make the sound first and get its timings ([docs/AUDIO.md](docs/AUDIO.md)).
5. Storyboard as a table, then build shot by shot with contact sheets (prompts 7 to 9).

For a different drawing manner (no outlines, soft shadows, gradients, a wobbly hand-drawn line), rewrite
`motionkit/look.py`. Everything else draws through it.

## Working with Claude

Open the repo in Claude Code with an Opus or Fable class model. `CLAUDE.md` gives it the rules. Three things make
the difference:

- **Claude cannot watch or listen.** It reviews by rendering stills and contact sheets and by running the checks.
  You watch the final render, at normal speed, on a phone.
- **Every remark becomes a rule or a check.** Say what you did not like; ask for it to be made impossible next
  time, not just fixed this time.
- **Sound first.** The voice or the song exists before the first shot is drawn.

## Licences

Fonts: Lilita One, DM Sans, DM Mono, Archivo Black, Bangers, Space Grotesk and Unbounded are under the SIL Open
Font License; Permanent Marker is under the Apache License 2.0. Each licence file sits beside its font. The audio under `examples/` is demo
material so that the examples render.
