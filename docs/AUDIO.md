# Narration and music

Sound comes first. The picture is then placed on the words and cut on the beats. A film needs two small files:

```
timing/words.json   {"lines": [{"words": [["Your", 0.08, 0.24], ["community", 0.32, 0.88], ...], "end": 3.24}, ...]}
timing/beats.json   {"bpm": 111.4, "beats": [0.41, 0.95, ...], "bars": [0.41, 2.56, ...]}
```

and a film reads them with `Track.load('timing')`, then asks `T.at('some words')` and `T.beat_near(t)`.

## Narration: three ways

**1. The ElevenLabs connector in Claude (no API key).** Add it from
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

**A song.** Make it in [Suno](https://suno.com) (the app, or its connector for Claude at suno.com/mcp), download
it on a plan that allows your use, and get the word timings from Suno's lyric alignment:

```
python -m motionkit.timing suno alignment.json timing/words.json
```

For any other song file, transcribe with Whisper (word timestamps on) and run
`python -m motionkit.timing whisper transcript.json timing/words.json`. Then **read the result against the
lyrics**: aligners miss repeated lines and long held notes.

**A music bed** for a voice-over: any instrumental. Trim it in the film (`skip`) so that it ends with the film.

**Beats** for either:

```
python -m motionkit.beats song.mp3 timing            # writes timing/beats.json
python -m motionkit.beats song.mp3 timing --bpm 128  # if you know the tempo
```

## In the film

```python
TRACK = T = Track.load('timing')
AUDIO = [dict(file='audio/narration.mp3', gain=0),
         dict(file='audio/bed.mp3', gain=-15, skip=5.6, fade_in=0.3)]
CUES = [(T.at('badge'), 'ding'), (T.at('Gary'), 'thud')]     # small synthesized sound effects
```

The renderer mixes everything and normalises to -14 LUFS. Look a word up with the shot's start when the word
is said more than once: `T.at('one user', after=cut[17])`.

## Before you publish

- Check that your plan allows commercial use of the voice and the music.
- Keep keys in environment variables. `.env` is git-ignored here; a key pasted into a prompt ends up in logs.
- The audio files under `examples/` are there so the examples render. Use your own in your videos.
