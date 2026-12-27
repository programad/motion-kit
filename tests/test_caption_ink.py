"""Ink bounds during a word's entrance, with an unchanged default for existing shots."""
import copy
import unittest
from types import SimpleNamespace

import cairo
import numpy as np

from motionkit import core as C, lyrics


def words(*tokens):
    return [SimpleNamespace(text=token, t0=1 + i * 0.11, t1=1.1 + i * 0.11) for i, token in enumerate(tokens)]


def masks(block, time):
    """Draw each word separately at its actual place so an overlap cannot hide behind the top word."""
    for index in range(len(block.words)):
        piece = copy.copy(block)
        piece.enter = block._way(index)
        for name in ('words', 'places', 'texts'):
            setattr(piece, name, [getattr(block, name)[index]])
        surface = cairo.ImageSurface(cairo.FORMAT_A8, 800, 360)
        piece.draw(cairo.Context(surface), time)
        surface.flush()
        yield np.frombuffer(surface.get_data(), np.uint8).reshape(360, surface.get_stride())[:, :800].copy()


class CaptionInk(unittest.TestCase):
    def setUp(self):
        clean = C.hand(0)
        clean.__enter__()
        self.addCleanup(clean.__exit__, None, None, None)
        self.box = (96, 72, 608, 216)

    def assert_clear(self, block, time):
        left, top, w, h = block.box
        occupied = np.zeros((360, 800), dtype=bool)
        visible = 0
        for mask in masks(block, time):
            ys, xs = np.nonzero(mask)
            if not xs.size:
                continue
            visible += 1
            self.assertGreaterEqual(xs.min(), left)
            self.assertLess(xs.max(), left + w)
            self.assertGreaterEqual(ys.min(), top)
            self.assertLess(ys.max(), top + h)
            self.assertFalse(np.any(occupied & (mask >= 128)))
            occupied |= mask >= 128
        self.assertGreater(visible, 0)

    def test_default_and_deliberate_crop(self):
        line = words('COMPUTAÇÃO')
        default = lyrics.Block(line, self.box, style='outline')
        explicit = lyrics.Block(line, self.box, style='outline', fit_ink=False)
        self.assertEqual(default.places, explicit.places)
        before = next(masks(default, 1.08127))
        self.assertTrue(np.any(before[:, :96]) or np.any(before[:, 704:]))
        safe = lyrics.Block(line, self.box, style='outline', fit_ink=True)
        self.assert_clear(safe, 1.08127)
        self.assertLess(safe.places[0][2], default.places[0][2])

    def test_accents_and_shadow_in_motion(self):
        for face in ('display', 'text', 'text-medium', 'mono'):
            block = lyrics.Block(words('CAFÉ', 'SÃO', 'JOÃO', 'AÇÃO!'), self.box, rows=[2, 2], gap=0,
                                 fname=face, style='outline', fit_ink=True)
            places = list(block.places)
            for t in (1.41127, 1.08127, 1.30127, 1.19127, 1.52, 1.84):
                with self.subTest(face=face, time=t):
                    self.assert_clear(block, t)
            self.assertEqual(places, block.places)
            self.assertEqual(block.places[0][1], block.places[1][1])
            self.assertLess(block.places[1][1], block.places[2][1])

    def test_marks_commas_and_original_timings(self):
        line = words('Na\u0303o,', 'ac\u0327a\u0303o')
        block = lyrics.Block(line, self.box, rows=1, style='plain', commas=True, upper=False,
                             enter=('pop', 'grow'), accent=('na\u0303o',), fit_ink=True)
        self.assertEqual(block.texts, ['Não,', 'ação'])
        self.assertEqual(block.accent, {'não'})
        self.assertEqual(line[0].text, 'Na\u0303o,')
        self.assertEqual(block.words, line)
        self.assertEqual((block.t0, block.t1), (line[0].t0, line[-1].t1 + 0.5))
        self.assert_clear(block, 1.2)

    def test_alignment_uses_outer_ink(self):
        for align in ('l', 'r', 'c'):
            block = lyrics.Block(words('É', 'já'), self.box, align=align, rows=1, size=54, style='plain',
                                 enter='grow', fit_ink=True)
            l, t, r, b = block.region
            self.assertAlmostEqual((t + b) / 2, 180)
            self.assertAlmostEqual({'l': l, 'r': r, 'c': (l + r) / 2}[align], {'l': 99, 'r': 701, 'c': 400}[align])
            self.assert_clear(block, 1.36)

    def test_punctuation_and_mixed_entrances(self):
        block = lyrics.Block(words('"', 'entre', 'parênteses'), self.box, rows=[1, 2], style='outline',
                             enter=['grow', 'pop'], fit_ink=True)
        self.assertEqual(len(block.places), 3)
        self.assert_clear(block, 1.5)

    def test_refuses_to_claim_unsupported_bounds(self):
        for case in ({'style': 'title'}, {'tilt': 0.2}, {'enter': 'slam'}, {'enter': ('pop', 'left')},
                     {'size': 0}, {'gap': -1}, {'rows': [0, 2]}, {'rows': [1]}, {'align': 'oops'}):
            with self.subTest(case=case), self.assertRaises(ValueError):
                lyrics.Block(words('UVA', 'MAÇÃ'), self.box, fit_ink=True, **{'style': 'outline', **case})
        with self.assertRaises(ValueError):
            lyrics.Block(words('UM', 'DOIS'), (0, 0, 8, 8), rows=1, style='plain', fit_ink=True)
        with C.hand(2), self.assertRaises(ValueError):
            lyrics.Block(words('UM'), self.box, style='outline', fit_ink=True)
        with self.assertRaises(ValueError):
            lyrics.Block([], self.box, style='outline', fit_ink=True)

    def test_scale_bounds_track_the_renderer(self):
        for i in range(-60, 1201):
            t = i / 1000
            k = C.lin(t, -0.06, 0.2)
            settle = 1 + 0.08 * C.spring(t, 0, 3, 7)
            self.assertLessEqual(C.out_back(k) * settle, 1.18)
            self.assertLessEqual((0.6 + 0.4 * C.out_cubic(k)) * settle, 1.05)
