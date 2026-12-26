"""Kinetic type uses the same ink, timing and safe-area rules as ordinary text."""
from pathlib import Path
import unittest
from unittest.mock import patch

import cairo
import numpy as np

from motionkit import core as C, kinetic as K, style


class KineticType(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.addClassCleanup(style.use, style.CURRENT)
        style.load(str(Path(__file__).resolve().parents[1] / 'styles/swiss-poster/brand.json'))

    def setUp(self):
        self.surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 420, 180)
        self.ctx = cairo.Context(self.surface)
        self.word = ('AÇÃO', 210, 118, 66)

    def pixels(self):
        self.surface.flush()
        return np.frombuffer(self.surface.get_data(), np.uint8).reshape(180, 420, 4).copy()

    def reference(self):
        c = self.ctx
        c.push_group()
        C.text(c, *self.word, style.CURRENT.ink, 'display')
        pattern = c.pop_group()
        surface = pattern.get_surface()
        surface.flush()
        return np.frombuffer(surface.get_data(), np.uint8).reshape(180, 420, 4)[:, :, 3].copy()

    def test_window_matches_the_full_ink_including_accents_and_counters(self):
        mask = self.reference()
        self.assertTrue(mask[:52].any())
        self.assertTrue(mask[119:].any())
        with K.window(self.ctx, *self.word) as width:
            self.ctx.paint()
        self.assertEqual(width, C.text_w('AÇÃO', 66, 'display'))
        np.testing.assert_allclose(self.pixels()[:, :, 3], mask, atol=2)

    def test_knockout_keeps_the_original_background_and_fills_counters(self):
        mask = self.reference()
        c = self.ctx
        c.set_source_rgb(1, 1, 1)
        c.paint()
        width = K.knockout(c, *self.word, col=(0, 0, 0, 1))
        self.assertEqual(width, C.text_w('AÇÃO', 66, 'display'))
        frame = self.pixels()
        self.assertTrue((frame[:, :, 3] == 255).all())
        self.assertTrue((frame[mask == 255, :3] == 255).all())
        y, x = np.where(mask)
        inner = np.s_[y.min():y.max()+1, x.min():x.max()+1]
        self.assertTrue((frame[inner][mask[inner] == 0, :3] == 0).all())
        self.assertTrue((frame[:5, :, :3] == 255).all())

    def test_outline_leaves_stroke_interiors_and_counters_empty(self):
        mask = self.reference()
        width = K.outline(self.ctx, *self.word, lw=0.025)
        self.assertEqual(width, C.text_w('AÇÃO', 66, 'display'))
        frame = self.pixels()[:, :, 3]
        self.assertTrue(((mask == 255) & (frame == 0)).any())
        self.assertTrue(((mask == 0) & (frame > 0)).any())

    def test_echo_samples_actual_earlier_times_and_resets_transforms(self):
        seen = []

        def draw(ctx, t, age):
            seen.append((t, age, ctx.get_matrix().x0))
            ctx.translate(20, 0)

        K.echo(self.ctx, 0.5, draw, n=3, dt=0.25)
        self.assertEqual(seen, [(-0.25, 3, 0), (0, 2, 0), (0.25, 1, 0), (0.5, 0, 0)])
        seen.clear()
        K.echo(self.ctx, 2, draw, n=0)
        self.assertEqual(seen, [(2, 0, 0)])

    def test_outer_clip_and_path_survive_even_when_nested_drawing_fails(self):
        c = self.ctx
        c.rectangle(0, 0, 210, 180)
        c.clip()
        c.rectangle(12, 13, 21, 32)
        expected = (c.clip_extents(), list(c.copy_path()), c.get_matrix(), c.get_operator())
        with self.assertRaisesRegex(RuntimeError, 'stop'):
            with K.window(c, *self.word):
                c.translate(25, 20)
                c.line_to(12, 7)
                raise RuntimeError('stop')
        K.knockout(c, *self.word)
        K.outline(c, *self.word)
        self.assertEqual((c.clip_extents(), list(c.copy_path()), c.get_matrix(), c.get_operator()), expected)
        self.assertFalse(self.pixels()[:, 210:].any())

    def test_word_safety_logs_follow_the_anchor_and_transform(self):
        c = self.ctx
        c.translate(7, 11)
        c.scale(0.5, 0.5)
        with patch.object(C, 'LOG', []):
            C.text(c, *self.word, style.CURRENT.ink, 'display')
            with K.window(c, *self.word):
                c.paint()
            K.knockout(c, *self.word)
            K.outline(c, *self.word)
            self.assertEqual([box[4] for box in C.LOG], ['AÇÃO'] * 4)
            for box in C.LOG[1:3]:
                np.testing.assert_allclose(box[:4], C.LOG[0][:4], atol=0.02)
            self.assertLess(C.LOG[3][0], C.LOG[0][0])

    def test_empty_word_cannot_paint_a_plate_or_unclip_the_frame(self):
        with K.window(self.ctx, ' ', 45, 110, 60):
            self.ctx.paint()
        K.knockout(self.ctx, '', 45, 110, 60, pad=1)
        self.assertFalse(self.pixels().any())

    def test_reject_invalid_sampling_and_stroke_parameters_before_drawing(self):
        for kw in ({'n': -1}, {'n': True}, {'n': 1.2}, {'dt': 0}, {'dt': float('inf')}):
            with self.assertRaises(ValueError):
                K.echo(self.ctx, 1, self.fail, **kw)
        with self.assertRaises(ValueError):
            K.outline(self.ctx, *self.word, lw=0)
        with self.assertRaises(ValueError):
            K.knockout(self.ctx, *self.word, pad=-1)
