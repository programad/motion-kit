"""Sound: effects on their time, one loudness for the whole film, mouths that match the words."""
import os, subprocess, tempfile, types, unittest, wave

import numpy as np

from motionkit import beats, camera, render, sfx, speech


def tone(path, *parts, sr=48000):
    """a WAV of a 440 Hz tone: (seconds, level) after (seconds, level)"""
    x = np.concatenate([np.sin(2 * np.pi * 440 * np.arange(int(sr * s)) / sr) * level for s, level in parts])
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def level(path, t0, t1, sr=48000):
    """the RMS level in dB of a stretch of an audio file"""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32)[int(t0 * sr):int(t1 * sr)]
    return 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)


def film(folder, **kw):
    """a stand-in for a loaded film"""
    return types.SimpleNamespace(_dir=folder, DUR=12.0, **kw)


class Mix(unittest.TestCase):
    def test_one_gain_for_the_whole_film(self):
        with tempfile.TemporaryDirectory() as d:
            tone(os.path.join(d, 'song.wav'), (6, 0.05), (6, 0.4))          # a quiet verse, then a loud chorus: 18 dB apart
            out = render.audio_mix(film(d, AUDIO='song.wav'), os.path.join(d, 'mix.m4a'), d)
            apart = level(out, 7, 11) - level(out, 1, 5)
            self.assertAlmostEqual(apart, 18.06, delta=0.5)

    def test_a_silent_song_and_a_silent_film(self):
        with tempfile.TemporaryDirectory() as d:
            tone(os.path.join(d, 'none.wav'), (2, 0.0))
            self.assertTrue(render.audio_mix(film(d, AUDIO='none.wav'), os.path.join(d, 'mix.m4a'), d))
            self.assertIsNone(render.audio_mix(film(d), os.path.join(d, 'mix.m4a'), d))

    def test_a_missing_file_is_a_finding(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIn('nope.mp3', render.check_audio(film(d, AUDIO='nope.mp3'))[0])
            self.assertIn('nope.mp3', render.check_audio(film(d, AUDIO={'file': 'nope.mp3', 'gain': -3}))[0])


class DrumStem(unittest.TestCase):
    def test_a_punch_on_three_hits_of_the_stem_lands_on_the_drum(self):
        with tempfile.TemporaryDirectory() as d:
            paths, true, _ = beats._synth(d)
            m = beats.analyse(paths['mix'], stem=paths['drums'])
            at = beats.hits(m, beats.onset_envelope(beats.spectrogram(beats.load_audio(paths['drums']))))
            self.assertEqual(len(at), 3)
            for b in at:
                cam = camera.Camera().punch(b, 0.14)
                frames = np.arange(int((b - 0.3) * 30), int((b + 0.5) * 30)) / 30
                peak = frames[np.argmax([cam.view(t)[0] for t in frames])]
                self.assertLess(np.abs(true - peak).min(), 1 / 30 + 0.005)          # within a frame of the drum itself
            self.assertTrue(os.path.getsize(beats.strip(os.path.join(d, 'hits.png'), paths['mix'], m, paths['drums'])) > 10000)


class Effects(unittest.TestCase):
    def heard(self, cues, dur=2.0):
        """the cues as samples"""
        with tempfile.TemporaryDirectory() as d:
            p = sfx.render(cues, dur, os.path.join(d, 'x.wav'))
            with wave.open(p) as w:
                return np.frombuffer(w.readframes(w.getnframes()), np.int16)[::2].astype(float)

    def test_a_riser_near_the_start_still_ends_on_its_cue(self):
        x = np.abs(self.heard([(0.4, 'riser')]))
        self.assertLess(x[int(0.41 * sfx.SR):].max(), 1)
        self.assertGreater(x[int(0.35 * sfx.SR):int(0.4 * sfx.SR)].max(), 1000)

    def test_a_cue_past_the_end(self):
        self.assertEqual(np.abs(self.heard([(9.0, 'ding')])).max(), 0)


class Mouths(unittest.TestCase):
    def shapes(self, word, lang='en'):
        """the visemes of a word"""
        return [v for v, _ in speech.sounds(word, lang)]

    def test_portuguese(self):
        self.assertEqual(self.shapes('bom', 'pt'), ['MBP', 'OH'])           # the lips stay open
        self.assertEqual(self.shapes('bom'), ['MBP', 'OH', 'MBP'])
        self.assertEqual(self.shapes('que', 'pt-br'), ['EE', 'EH'])         # a silent u
        self.assertEqual(self.shapes('gato', 'pt')[-1], 'OO')
        self.assertEqual(self.shapes('make'), ['MBP', 'AA', 'EE'])          # and English keeps its silent e

    def test_the_mouth_is_open_when_the_word_starts_and_never_pops(self):
        track = speech.lipsync([('oi', 0.5, 0.9), ('bom', 1.5, 1.9), ('mal', 1.95, 2.4), ('oba', 2.41, 2.8)])
        for t0 in (0.5, 1.5, 1.95, 2.41):
            self.assertGreater(speech.mouth_at(track, t0)['k'], 0.99, t0)
        self.assertEqual(speech.mouth_at(track, 1.3)['k'], 0)               # at rest in the pause
        before = None
        for i in range(3300):
            m = speech.mouth_at(track, i / 1000)
            now = {k: v if k == 'k' else v * m['k'] for k, v in m.items()}
            if before:
                self.assertLess(max(abs(now[k] - before[k]) for k in now), 0.05, i / 1000)
            before = now


if __name__ == '__main__':
    unittest.main()
