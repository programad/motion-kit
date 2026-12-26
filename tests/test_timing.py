"""Words and beats: finding a phrase, and reading what the voice and music tools give."""
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import mock_open, patch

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

    def test_explicit_accent_cannot_fall_back_to_a_different_word(self):
        for said, query in (('avô', 'avó'), ('e', 'é'), ('por', 'pôr'), ('sabiá', 'sábia')):
            with self.subTest(said=said, query=query), self.assertRaises(KeyError):
                track(said).at(query)

    def test_decomposed_accent_in_a_mixed_phrase(self):
        tr = track('e', 'ação', 'É', 'ação', 'E\u0301', 'ação')
        self.assertEqual(tr.at('e\u0301 acao'), 1.0)
        self.assertEqual(tr.at('é acao', nth=2), 2.0)
        with self.assertRaises(KeyError):
            tr.at('é acao', nth=3)

    def test_exact_phrase_still_wins_over_earlier_fallback(self):
        tr = track('é', 'ação', 'é', 'acao')
        self.assertEqual(tr.at('é acao'), 1.0)
        with self.assertRaises(KeyError):
            tr.at('é acao', nth=2)

    def test_inclusive_after_with_a_decimal_offset(self):
        tr = timing.Track([{'words': [['água', 0.7, 1.0], ['água', 2.0, 2.3]]}], offset=0.1)
        self.assertAlmostEqual(tr.at('água', after=0.8), 0.8)
        self.assertAlmostEqual(tr.at('agua', after=0.8 + 2e-9), 2.1)

    def test_after_tolerance_does_not_grow_with_elapsed_time(self):
        tr = timing.Track([{'words': [['céu', 3600.0, 3600.2]]}])
        with self.assertRaises(KeyError):
            tr.at('céu', after=3600.000001)

    def test_a_dash_between_the_words(self):
        self.assertEqual(self.T.at('bom mas'), 1.0)

    def test_after_and_nth(self):
        self.assertEqual(self.T.at('é bom', after=1.0), 4.5)
        self.assertEqual(self.T.at('é bom', nth=2), 4.5)

    def test_invalid_occurrence_cannot_select_another_cue(self):
        tr = track('marker', 'pause', 'marker')
        for lookup in (tr.find, tr.at, tr.end):
            for nth in (0, -1, -3):
                with self.subTest(lookup=lookup.__name__, nth=nth):
                    with self.assertRaisesRegex(ValueError, 'nth must be a positive integer'):
                        lookup('marker', nth=nth)
            for nth in (True, False, 1.0, 1.5, '2', None):
                with self.subTest(lookup=lookup.__name__, nth=nth):
                    with self.assertRaisesRegex(TypeError, 'nth must be a positive integer'):
                        lookup('marker', nth=nth)

    def test_occurrence_is_checked_even_when_the_word_is_missing(self):
        with self.assertRaisesRegex(ValueError, 'nth must be a positive integer'):
            track('marker').at('absent', nth=0)

    def test_occurrences_count_from_one_after_the_time_filter(self):
        tr = track('marker', 'pause', 'marker', 'marker')
        self.assertEqual(tr.at('marker', after=1.0), 1.0)
        self.assertEqual(tr.end('marker', nth=2, after=1.0), 1.9)
        with self.assertRaises(KeyError):
            tr.find('marker', nth=3, after=1.0)

    def test_a_missing_phrase_says_what_is_there(self):
        with self.assertRaisesRegex(KeyError, 'said at 3.50s'):
            self.T.at('ação começou')
        with self.assertRaisesRegex(KeyError, 'close words: parou'):
            self.T.at('paro')
        with self.assertRaises(KeyError):
            self.T.at('...')


class TimingCheck(unittest.TestCase):
    def check_file(self, data, *args):
        source = mock_open(read_data=json.dumps(data, ensure_ascii=False))
        stdout = io.StringIO()
        with patch.object(timing, 'open', source, create=True), redirect_stdout(stdout):
            timing._main(['timing', 'check', 'words.json', *args])
        source.assert_called_once_with('words.json', encoding='utf-8')
        source.return_value.write.assert_not_called()
        return stdout.getvalue()

    def test_portuguese_exact_threshold_and_final_word_end(self):
        data = {'lines': [{'words': [['Já', 0.10], ['ac\u0327a\u0303o', 0.18]], 'end': 0.45}]}
        self.assertIn('2 words', self.check_file(data, '--duration', '0.45'))
        tr = timing.Track(data['lines'])
        self.assertEqual(tr.at('ação'), 0.18)
        self.assertEqual(tr.end('ação'), 0.45)
        self.assertEqual(tr.words[1].text, data['lines'][0]['words'][1][0])

    def test_exact_minimum_word_length(self):
        tr = timing.Track([{'words': [['café', 0.2, 0.27], ['ação', 0.7, 0.77]]}])
        self.assertEqual(tr.slips(), [])

    def test_check_never_treats_an_extra_path_as_a_conversion_destination(self):
        with patch.object(timing, 'open', create=True) as source, self.assertRaisesRegex(SystemExit, 'usage'):
            timing._main(['timing', 'check', 'source.json', 'destination.json'])
        source.assert_not_called()

    def test_short_words_can_have_bad_spans_too(self):
        for end in (0.5, 0.4):
            with self.subTest(end=end), self.assertRaisesRegex(SystemExit, '"é" must end after'):
                self.check_file({'lines': [{'words': [['é', 0.5, end]]}]})

    def test_report_each_issue_and_keep_original_text(self):
        data = {'lines': [{'words': [['É', 0.1, 0.14], ['a', 0.14, 0.4]]},
                          {'words': [['Café', 0.6, 0.61], ['já', 1.0, 1.2]]}]}
        with self.assertRaises(SystemExit) as caught:
            self.check_file(data, '--duration', '1.1')
        message = str(caught.exception)
        self.assertIn('0.040s apart', message)
        self.assertIn('"Café" lasts', message)
        self.assertIn('"já" spans 1.000–1.200s outside', message)

    def test_film_bounds_are_optional_and_use_the_offset(self):
        tr = timing.Track([{'words': [['avó', 0, 0.3], ['avô', 1.0, 1.5]]}], offset=-0.1)
        self.assertEqual(tr.slips(), [])
        self.assertEqual([t for t, _ in tr.slips(duration=1.2)], [-0.1, 0.9])
        self.assertEqual(timing.Track([{'words': [['pé', 0, 0.1 + 0.2]]}]).slips(duration=0.3), [])

    def test_invalid_durations(self):
        for duration in (0, -1, True, float('nan'), float('inf')):
            with self.subTest(duration=duration), self.assertRaisesRegex(ValueError, 'duration'):
                track('céu').slips(duration=duration)

    def test_reject_missing_or_malformed_times(self):
        for data in ({}, {'lines': []}, {'lines': [{'words': [['dia', 0.1]]}]},
                     {'lines': [{'words': [['dia', 0.1, False]]}]},
                     {'lines': [{'words': [['dia', -1, 0]]}]},
                     {'lines': [{'words': [['dia', 0]], 'end': float('nan')}]},
                     {'lines': [{'words': [['dia', '0.1', 0.2]]}]}):
            with self.subTest(data=data), self.assertRaisesRegex(SystemExit, 'words.json'):
                self.check_file(data)

    def test_non_finite_word_from_a_programmatic_track(self):
        tr = timing.Track([{'words': [['só', 0.1, float('inf')]]}])
        self.assertIn('non-finite', tr.slips()[0][1])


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
