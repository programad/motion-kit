"""A whiteboard wipe only touches the grouped old drawing."""
import math
import unittest

import cairo

from motionkit.lines import erase_board


class BoardEraser(unittest.TestCase):
    box = (8, 4, 80, 32)

    def setUp(self):
        self.image = cairo.ImageSurface(cairo.FORMAT_A8, 96, 40)
        self.ctx = cairo.Context(self.image)

    def alpha(self, x, y):
        self.image.flush()
        return self.image.get_data()[self.image.get_stride() * y + x]

    def cross(self):
        c = self.ctx
        c.rectangle(0, 18, 96, 4)
        c.fill()
        c.rectangle(44, 0, 3, 40)
        c.fill()

    def test_start_and_clip(self):
        self.ctx.rectangle(0, 0, 60, 40)
        self.ctx.clip()
        erase_board(self.ctx, self.cross, self.box, -1)
        self.assertEqual([self.alpha(x, 19) for x in (0, 7, 8, 59, 60, 88)], [0, 0, 255, 255, 0, 0])
        self.assertEqual([self.alpha(45, y) for y in (3, 4, 35, 36)], [0, 255, 255, 0])

    def test_intersections_fade_once(self):
        erase_board(self.ctx, self.cross, self.box, 1.5)
        self.assertEqual(self.alpha(11, 19), self.alpha(45, 19))
        self.assertEqual(self.alpha(45, 19), self.alpha(45, 12))
        self.assertAlmostEqual(self.alpha(45, 19), 255 * 0.06, delta=1)
        self.assertEqual(self.alpha(52, 12), 0)

    def test_clean_wipe_preserves_board_and_fresh_ink(self):
        c = self.ctx
        c.set_source_rgba(0, 0, 0, 0.4)
        c.rectangle(0, 20, 96, 3)
        c.fill()
        before = bytes(self.image.get_data())
        c.set_source_rgb(0, 0, 0)
        erase_board(c, self.cross, self.box, 1, ghost=0)
        self.assertEqual(before, bytes(self.image.get_data()))
        c.rectangle(15, 14, 3, 3)
        c.fill()
        self.assertEqual(self.alpha(16, 15), 255)

    def test_front_moves_in_drawing_coordinates(self):
        c = self.ctx
        c.scale(2, 1)
        c.translate(2, 0)
        calls = []
        erase_board(c, lambda: (calls.append(1), c.paint()), (2, 0, 40, 40), 0.5,
                    soft=8, ghost=0, smudge=0)
        self.assertEqual(calls, [1])
        self.assertEqual(self.alpha(36, 12), 0)
        self.assertEqual(self.alpha(60, 12), 255)
        ramp = [self.alpha(x, 12) for x in range(40, 56)]
        self.assertEqual(sorted(set(ramp)), ramp)
        self.assertAlmostEqual(sum(ramp) / len(ramp), 127.5, delta=1)

    def test_smudge_stays_near_edge(self):
        erase_board(self.ctx, self.cross, self.box, 0.5, soft=24, smudge=8)
        self.assertGreater(self.alpha(52, 8), 0)
        self.assertEqual(self.alpha(32, 8), 0)
        self.assertEqual(self.alpha(60, 8), 0)
        self.assertEqual(self.alpha(74, 19), 255)
        self.assertAlmostEqual(self.alpha(18, 19), 255 * 0.06, delta=1)

    def test_repeated_seek_and_callback_isolation(self):
        def draw():
            c = self.ctx
            c.translate(1, 0)
            self.cross()
            c.rectangle(0, 0, 2, 2)
            c.clip()
            c.set_operator(cairo.OPERATOR_CLEAR)
        self.ctx.move_to(0, 3)
        self.ctx.line_to(5, 5)
        path = list(self.ctx.copy_path())
        frames = []
        for k in (0.4, 0.98, 0.4):
            self.image.get_data()[:] = bytes(self.image.get_stride() * 40)
            self.image.mark_dirty()
            erase_board(self.ctx, draw, self.box, k)
            self.assertEqual(path, list(self.ctx.copy_path()))
            self.assertEqual(self.ctx.get_operator(), cairo.OPERATOR_OVER)
            self.assertEqual(self.ctx.clip_extents(), (0, 0, 96, 40))
            self.assertEqual(self.ctx.user_to_device(0, 0), (0, 0))
            frames.append(bytes(self.image.get_data()))
        self.assertEqual(frames[0], frames[2])
        self.assertNotEqual(frames[0], frames[1])

    def test_drawing_error_does_not_publish_or_leak_group(self):
        def fail():
            self.ctx.paint()
            raise RuntimeError('example')
        with self.assertRaisesRegex(RuntimeError, 'example'):
            erase_board(self.ctx, fail, self.box, 0.5)
        self.assertFalse(any(self.image.get_data()))
        self.ctx.paint()
        self.assertEqual(self.alpha(1, 1), 255)
        self.assertEqual(self.alpha(46, 18), 255)

    def test_invalid_geometry_is_rejected_before_drawing(self):
        for options in (dict(soft=0), dict(ghost=1.1), dict(ghost=-0.1), dict(smudge=-1),
                        dict(soft=math.nan), dict(smudge=math.inf)):
            with self.assertRaises(ValueError):
                erase_board(self.ctx, self.fail, self.box, 0.5, **options)
        for dims in ((0, 0, 0, 10), (0, 0, 10, -1), (math.nan, 0, 10, 10)):
            with self.assertRaises(ValueError):
                erase_board(self.ctx, self.fail, dims, 0.5)
        with self.assertRaises(ValueError):
            erase_board(self.ctx, self.fail, self.box, math.nan)
