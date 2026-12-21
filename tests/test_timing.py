"""Words and beats: finding a phrase, and reading what the voice and music tools give."""
import unittest

from motionkit import timing


def track(*words):
    """a Track of these words, half a second apart"""
    return timing.Track([{'words': [[w, i * 0.5, i * 0.5 + 0.4] for i, w in enumerate(words)], 'end': len(words) * 0.5}])


class Find(unittest.TestCase):
    T = track('Isso', 'é', 'bom,', '—', 'mas', 'e', 'a', 'Ação', 'parou', 'é', 'bom')

    def test_accented_words(self):
        self.assertEqual(self.T.at('isso é bom'), 0.0)
        self.assertEqual(self.T.at('é'), 0.5)
        self.assertEqual(self.T.at('ação parou'), 3.5)

    def test_accents_tell_words_apart(self):
        self.assertEqual(self.T.at('e'), 2.5)                      # not the "é" before it

    def test_a_phrase_typed_without_accents(self):
        self.assertEqual(self.T.at('acao parou'), 3.5)

    def test_a_dash_between_the_words(self):
        self.assertEqual(self.T.at('bom mas'), 1.0)

    def test_after_and_nth(self):
        self.assertEqual(self.T.at('é bom', after=1.0), 4.5)
        self.assertEqual(self.T.at('é bom', nth=2), 4.5)

    def test_a_missing_phrase_says_what_is_there(self):
        with self.assertRaisesRegex(KeyError, 'said at 3.50s'):
            self.T.at('ação começou')
        with self.assertRaisesRegex(KeyError, 'close words: parou'):
            self.T.at('paro')
        with self.assertRaises(KeyError):
            self.T.at('...')


def texts(d):
    """the words of a converter's answer, line by line"""
    return [' '.join(w[0] for w in line['words']) for line in d['lines']]


class Converters(unittest.TestCase):
    def test_elevenlabs_words(self):
        say = '[warmly] Hello there. [laughs softly] We ship.'.split()
        got = timing.from_elevenlabs([{'text': w, 'start': i / 2, 'end': i / 2 + 0.4} for i, w in enumerate(say)])
        self.assertEqual(texts(got), ['Hello there.', 'We ship.'])

    def test_elevenlabs_characters(self):
        text = '[laughs softly] Olá, você.'
        got = timing.from_elevenlabs({'alignment': {
            'characters': list(text), 'character_start_times_seconds': [i / 10 for i in range(len(text))],
            'character_end_times_seconds': [i / 10 + 0.1 for i in range(len(text))]}})
        self.assertEqual(texts(got), ['Olá, você.'])
        self.assertAlmostEqual(got['lines'][0]['words'][0][1], 1.6)

    def test_suno_drops_sections_and_backing_vocals(self):
        frags = ['[Verse', ' 1]\n', 'Que', ' go', 'at', ' (oh', ' yeah)', ' hoje\n', '(hey)', ' fim', ' (never closed\n', 'nova']
        got = timing.from_suno({'words': [{'word': w, 'start_s': i / 2, 'end_s': i / 2 + 0.4} for i, w in enumerate(frags)]})
        self.assertEqual(texts(got), ['Que goat hoje', 'fim', 'nova'])

    def test_whisper(self):
        got = timing.from_whisper({'segments': [{'words': [{'word': ' Ação', 'start': 0.1, 'end': 0.4}, {'word': ' já.', 'start': 0.5, 'end': 0.7}]}]})
        self.assertEqual(texts(got), ['Ação já.'])


if __name__ == '__main__':
    unittest.main()
