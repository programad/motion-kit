# Narration and music

Sound comes first. The picture is then placed on the words and cut on the beats. A film needs two small files:

```
timing/words.json   {"lines": [{"words": [["Your", 0.08, 0.24], ["community", 0.32, 0.88], ...], "end": 3.24}, ...]}
timing/beats.json   {"bpm": 111.4, "beats": [0.41, 0.95, ...], "bars": [0.41, 2.56, ...]}
```

and a film reads them with `Track.load('timing')`, then asks `T.at('some words')` and `T.beat_near(t)`.

## With no voice or music service

**Your own voice.** Record it, then get the time of every word with Whisper, which runs on your computer:

```bash
pip install openai-whisper
whisper voice.mp3 --word_timestamps True --output_format json --output_dir .
python -m motionkit.timing whisper voice.json timing/words.json
```

**Music you have the rights to**: find its beats with `python -m motionkit.beats` ([Beats](#beats-found-in-the-waveform), below).

**No voice at all**: tell the story in on-screen text, and mark the hits with the kit's sound effects (`CUES`,
[In the film](#in-the-film)). They are synthesized, so they need no licence.

## AI narration: three ways, each needs an account or a key

**1. The ElevenLabs connector in Claude (an ElevenLabs account, no API key).** Add it from
[claude.com/connectors/elevenlabs](https://claude.com/connectors/elevenlabs) and ask:

```
Generate this narration with ElevenLabs, in a <warm, dry, fast...> voice, and give me the audio and the word
timings: <script>
```

Save the word list it returns and convert it:

```
python -m motionkit.timing elevenlabs words-raw.json timing/words.json
```

**2. The ElevenLabs API (your key).** Set `ELEVENLABS_API_KEY` in your shell, never in a prompt or a file you commit.

```
curl -s -X POST "https://api.elevenlabs.io/v1/text-to-speech/<voice_id>/with-timestamps" \
  -H "xi-api-key: $ELEVENLABS_API_KEY" -H "Content-Type: application/json" \
  -d '{"text": "Your script.", "model_id": "<model>"}' > tts.json
python -c "import json,base64; d=json.load(open('tts.json')); open('narration.mp3','wb').write(base64.b64decode(d['audio_base64']))"
python -m motionkit.timing elevenlabs tts.json timing/words.json
```

**3. fal.ai (your key).** Set `FAL_KEY`. fal hosts ElevenLabs voices and others behind one API; ask for
timestamps and convert the same way. Model ids and prices change, so have Claude read the model's page on
fal.ai first.

```
Use fal.ai (key in $FAL_KEY) to generate this narration with word timestamps, save narration.mp3 and
timing/words.json: <script>
```

## Music

**An AI song** (needs a Suno account). Make it in [Suno](https://suno.com) (the app, or its connector for Claude
at suno.com/mcp), download it on a plan that allows your use, and get the word timings from Suno's lyric
alignment:

```
python -m motionkit.timing suno alignment.json timing/words.json
```

For any other song file, transcribe with Whisper (word timestamps on) and run
`python -m motionkit.timing whisper transcript.json timing/words.json`. Then **read the result against the
lyrics**: aligners miss repeated lines and long held notes.

**Keep stage directions out of a Suno lyric.** A line in parentheses, such as a spoken aside, is often not sung
as written, and Suno's aligner then pins later lines to the wrong places: one song came back with its bridge text
on the first 100 seconds. Put asides in square-bracket tags (`[Spoken]`) or leave them out. If the labels are
already wrong, the syllable times usually still are right: keep the times, give each sung line its own words in
order (share the line's syllable times among its words by their syllable counts), and check the result against
the audio, function words to within about 0.2 s.

**A music bed** for a voice-over: any instrumental you have the rights to. Trim it in the film (`skip`) so that it
ends with the film.

### Beats, found in the waveform

For any song or music bed:

```bash
python -m motionkit.beats song.mp3 timing                           # writes timing/beats.json
python -m motionkit.beats song.mp3 timing --bpm 128                 # if your music tool tells you the tempo
python -m motionkit.beats song.mp3 timing --downbeat 2              # if the bars start one beat late
python -m motionkit.beats song.mp3 --score timing/beats.json        # check any beat map against the song
python -m motionkit.beats song.mp3 timing --stem drums.wav          # beats from the drum stem, bars from the mix
python -m motionkit.beats song.mp3 timing --stem drums.wav --strip out/hits.png      # and a picture of three hits
```

**With a drum stem** (`--stem`, as long as the mix and starting with it): the tempo and the bar lines still come
from the mix, and the beats are tracked on the stem's onsets at that tempo, so camera punches and effect hits land
on clean drum hits. It prints the fit line of both maps (`mix:` and `stem:`), and how far the mix's bar lines sit
from the stem's beats; it warns when that is over 0.05 s or the lengths differ, which means the stem is not aligned.
`beats.json` says which one its beats came from (`"onsets": "stem"`). `--score map.json --stem drums.wav` scores a
map against both. `--strip` draws three hits to look at: the frames of a camera punch set on the beat, and under them the
onsets of the mix (grey) and of the stem (yellow) with a dot where the hit sounds. The dot belongs on the beat's line:

![Three hits of a test song: the camera punch is largest on the beat, and the stem's onset sits on the beat's line](img/stem-hits.jpg)

How it finds them, with numpy and ffmpeg only:

1. **Onsets.** The song is decoded to mono and cut into 12 ms steps. For each step it adds up how much louder
   every frequency got than in the step before: peaks are drum hits and note starts.
2. **Tempo.** That onset curve repeats at the beat. Its autocorrelation (the curve compared with itself, shifted)
   peaks at the beat spacing. It searches 70 to 190 bpm, preferring tempos near 120 when a half or a double also
   fits, or within 4 % of `--bpm`.
3. **Beats.** Dynamic programming picks the chain of onsets that is strongest overall while staying close to that
   spacing (after D. Ellis, 2007). Each beat sits on a real hit, so the map follows a tempo that breathes. The chain is
   then walked back over the hits before it, to the first one played, and every time is moved 28 ms later: that is how
   long before it sounds a hit already shows in the curve of step 1 (measured on drum hits placed by hand).
4. **Bars.** Every fourth beat. Of the four ways to start counting, it takes the one whose beats carry the most
   bass (the kick on the one). `--downbeat` overrides it.
5. **Fit.** It prints how much stronger the onsets are at its beats than on average (1 is chance), and the same
   for the beats moved half a beat later. The first must be higher; if not, the map is on the off-beats and it
   says so. It also says so when the hits come 20 ms or more after the beats, or before them, all through the song: a
   map made before 21 Dec 2026 is 24 to 28 ms early (less than one frame), so make it again when you change its film.

A fast song can be read at half its tempo (150 bpm as 75): every beat it gives is a real one, but every second one is
missing. Give the tempo with `--bpm`.

What the examples measure:

| Song | Tempo | Fit of the map | Same beats half a beat later | Plain tempo grid from the first beat |
|---|---|---|---|---|
| Goat on My Car | 128 bpm | 3.45 | 1.63 | 0.57, and 0.28 s off at the end |
| One User | 179 bpm | 2.82 | 1.10 | 1.03, and 0.98 s off at the end |
| Kerfuffle music bed | 111 bpm | 3.67 | 2.55 | 1.62, and 0.18 s off at the end |

That last column is why the BPM alone is not used: a tempo rounded to a whole number, laid from the first beat,
drifts further from the music with every bar, and a cut must sit within 0.05 s of a beat. For a passage with no
steady pulse (a free intro, a spoken bridge), cut on words instead and list those cuts in `OFFBEAT` with the
reason.

## In the film

```python
TRACK = T = Track.load('timing')
AUDIO = [dict(file='audio/narration.mp3', gain=0),
         dict(file='audio/bed.mp3', gain=-15, skip=5.6, fade_in=0.3)]
CUES = [(T.at('badge'), 'ding'), (T.at('Gary'), 'thud')]     # small synthesized sound effects
```

The renderer mixes everything and brings it to -14 LUFS with one gain for the whole film (a quiet verse stays quieter than the chorus after it) and a limiter for the peaks. An `AUDIO` file that is not there is a finding of `--check`. Look a word up with the shot's start when the word
is said more than once: `T.at('one user', after=cut[17])`. A voice-over film cuts on the beats of its music bed:
`Track.load('timing/promo', beats_from='timing/bed', beats_offset=-5.6)` when the bed starts 5.6 s into its file.

For repeated words, `T.find`, `T.at` and `T.end` count matches from 1. For example,
`T.at('marker', nth=2, after=4.0)` finds the second match starting at or after four seconds.
Use a positive integer for `nth`. Zero, negative numbers, booleans, floats and strings raise an error.

## Lip sync for a mascot

`motionkit.lips` turns word timings into the nine cartoon mouth shapes. With `espeak-ng` installed (free,
`apt install espeak-ng` or `brew install espeak-ng`) it reads each word as phonemes in its language
(`lips.from_words(words, 'pt-br')`); without it, letters. `lips.envelope(audio)` lets loudness open the jaw: use a
vocal stem for a song, a full mix opens it on the drums. Rhubarb Lip Sync (free, MIT, set `RHUBARB` to its binary)
reads the mouth shapes from the audio itself (`lips.from_rhubarb`). Worked example: `examples/mascot-lab`;
findings: `docs/MASCOT-RIG.md`.

## Before you publish

- Check that your plan allows commercial use of the voice and the music. Free plans of ElevenLabs and Suno do not,
  and ElevenLabs asks free users to credit it; a paid plan gives commercial rights.
- Keep keys in environment variables. `.env` is git-ignored here; a key pasted into a prompt ends up in logs.
- The audio files under `examples/` are there so the examples render. Use your own in your videos.
