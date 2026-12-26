"""Optional shot reading times and review-sheet annotations."""

import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import cairo

from motionkit import core as C, expect, render


def film(*entries):
    return SimpleNamespace(DUR=4, SHOTS=[(0, 2, None), (2, 4, None)], READS=list(entries))


def target(t):
    return [(10, 10, C.W * 0.6, C.H * 0.6, 'dial')]


class Reads(unittest.TestCase):
    def test_opt_in_and_existing_expectations(self):
        m = SimpleNamespace(DUR=2)
        self.assertEqual(expect.check(m, self.fail), [])
        m.EXPECT = [expect.at('dial', 0, x=-100)]
        m.READS = [(1.75, 'turn', 'big')]
        self.assertEqual(len(expect.check(m, target)), 2)

    def test_exact_handoffs_and_cut_belong_to_next_shot(self):
        m = film((0.25, 'reach', 'medium'), (1, 'switch', 'small'), (2, 'light', 'big'))
        self.assertEqual(expect.reads(m, self.fail), [])

    def test_overlap_identifies_next_read(self):
        lines = expect.check(film((0, 'reach', 'medium'), (0.74, 'press', 'big')), self.fail)
        self.assertEqual(len(lines), 1)
        self.assertIn("overlaps 'press'", lines[0])
        self.assertIn('0.75s', lines[0])

    def test_shot_boundary_and_film_end(self):
        for t in (1.01, 3.01):
            with self.subTest(t=t):
                self.assertIn('shot ends', expect.reads(film((t, 'button', 'small')), self.fail)[0])

    def test_small_screen_area_earns_a_longer_hold(self):
        m = film((1.5, 'needle lands', 'big', 'dial'))
        self.assertEqual(expect.check(m, target), [])
        tiny = lambda t: [(10, 10, 20, 20, 'dial')]
        self.assertIn('needs 1s', expect.check(m, tiny)[0])

    def test_settled_target_can_disappear_on_the_cut(self):
        m = film((1.5, 'result', 'big', 'dial'))
        self.assertEqual(expect.check(m, lambda t: target(t) if t < 2 else []), [])

    def test_tag_is_required_for_the_whole_hold(self):
        m = film((0, 'result', 'big', 'dial'))
        self.assertIn('start', expect.check(m, lambda t: [(-30, 0, 1, 10, 'dial')])[0])
        self.assertIn('loses', expect.check(m, lambda t: [] if .2 < t < .3 else target(t))[0])
        moving = lambda t: [(10 + 100 * t, 10, 210 + 100 * t, 210, 'dial')]
        self.assertIn('settled', expect.check(m, moving)[0])

    def test_invalid_entries_are_findings(self):
        for bad in ((True, 'a', 'big'), (-1, 'a', 'big'), (float('nan'), 'a', 'small'),
                    (4, 'a', 'big'), (1, 'a', 'near'), (0, ' ', 'big'), (0, 'a', 'small', None),
                    'bad', (), (1, 'a', [])):
            with self.subTest(bad=bad):
                self.assertIn('READS item', expect.check(film(bad), self.fail)[0])
        self.assertIn('order', expect.check(film((1, 'a', 'big'), (0, 'b', 'big')), self.fail)[0])

    def test_sheet_notes_stay_with_their_shots_and_out_of_frame_strips(self):
        m = film((0, 'reach', 'big'), (1, 'button', 'small'), (2, 'light', 'medium'))
        frame = np.zeros((90, 160, 4), dtype=np.uint8)
        with tempfile.TemporaryDirectory() as d, patch.object(render, 'frame', return_value=frame), \
                patch.object(C, 'text') as text, patch.object(C, 'text_w', return_value=100), \
                patch.object(render, 'shot_at', return_value=m.SHOTS[0]), patch.object(C, 'RS', 1):
            def height(source, times=None):
                text.reset_mock()
                path = render.sheet(source, os.path.join(d, 'sheet.png'), cols=1, tw=160, times=times)
                return cairo.ImageSurface.create_from_png(path).get_height()

            plain = height(film())
            self.assertEqual(height(m), plain + 60)
            lines = [call.args[1] for call in text.call_args_list]
            self.assertEqual(lines[1:3], ['0s  big  reach', '1s  small  button'])
            self.assertEqual(lines[-1], '2s  medium  light')
            self.assertEqual(height(m, [0, 1]), plain)
            self.assertEqual(len(text.call_args_list), 2)
