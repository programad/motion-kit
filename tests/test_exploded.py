"""Timing, drawing order and screen anchors for the exploded-view widget."""
import math
import unittest
from unittest.mock import patch

import cairo

from motionkit import core as C, widgets as W


def blank(ctx, travel):
    pass


def sample(**kw):
    return W.ExplodedPart(blank, (10, 20), (30, 40), **kw)


def canvas():
    return cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 316, 198))


class ExplodedTest(unittest.TestCase):
    def setUp(self):
        # Our fixtures use a full-size canvas even when a previous preview used a smaller scale.
        scale = patch.object(C, 'RS', 1.0)
        scale.start()
        self.addCleanup(scale.stop)

    def test_midpoint_and_exact_limits(self):
        p = sample(arc=(7, -4))
        self.assertEqual(p.pose(-9), (10, 20, 0))
        self.assertEqual(p.pose(.5), (27, 26, .5))
        self.assertEqual(p.pose(9), (30, 40, 1))

    def test_empty_and_single_part(self):
        ctx = canvas()
        self.assertEqual(W.exploded(ctx, (), .3), [])
        self.assertEqual(W.exploded(ctx, [sample()], .5, stagger=.99), [(20, 30, .5)])

    def test_opening_order_and_return(self):
        ctx = canvas()
        parts = [sample() for _ in range(5)]
        def phases(k):
            return [u for x, y, u in W.exploded(ctx, iter(parts), k, stagger=.6)]
        self.assertEqual(phases(0), [0] * 5)
        self.assertEqual(phases(1), [1] * 5)
        self.assertEqual(sum(u > 0 for u in phases(.1)), 1)
        self.assertEqual(sum(u < 1 for u in phases(.9)), 1)
        self.assertGreater(phases(.9)[-2], phases(.9)[-1])
        for i in range(101):
            values = phases(i / 100)
            self.assertEqual(values, sorted(values, reverse=True))

    def test_depth_is_independent_of_start_order(self):
        seen = []
        parts = [W.ExplodedPart(lambda c, u, n=n: seen.append((n, u)), (0, 0), (10, 0), depth=d)
                 for n, d in enumerate([7, 2, 2, -1])]
        poses = W.exploded(canvas(), parts, .41)
        self.assertEqual([n for n, _ in seen], [3, 1, 2, 0])
        self.assertEqual([u for n, u in seen], [poses[n][2] for n, u in seen])

    def test_no_stagger_and_endpoint_seek(self):
        ctx = canvas()
        parts = [sample(arc=(2, 6)) for _ in range(19)]
        self.assertEqual(W.exploded(ctx, parts, .47, stagger=0), [parts[0].pose(.47)] * len(parts))
        for k in [1, 0, 1, 0]:
            self.assertEqual(W.exploded(ctx, parts, k, stagger=.9999), [parts[0].pose(k)] * len(parts))

    def test_camera_moves_pin_but_not_text_box(self):
        def draw(c, travel):
            c.rotate(math.pi / 2)
            return W.anchor(c, 4, 0)
        part = W.ExplodedPart(draw, (0, 0), (14, 6), label='Cap', box=(110, 20, 50, 28))
        for scale in [.5, 1, 2]:
            ctx = canvas()
            ctx.scale(scale, scale)
            ctx.translate(12, 9)
            ctx.scale(2, 2)
            with patch.object(C, 'RS', scale), patch.object(W, 'connector') as line, patch.object(C, 'text_box') as text:
                W.exploded(ctx, [part], 1)
                self.assertEqual(line.call_args.args[1], (110, 29))
                self.assertEqual(line.call_args.args[2], (40, 29))
                self.assertEqual(text.call_args.args[1:6], ('Cap', 110, 20, 50, 28))

    def test_pin_defaults_to_centre_and_rest_has_no_caption(self):
        part = sample(label='Base', box=(65, 70, 100, 30))
        with patch.object(W, 'connector') as line, patch.object(C, 'text_box') as text:
            W.exploded(canvas(), [part], 0)
            line.assert_not_called()
            text.assert_not_called()
            W.exploded(canvas(), [part], 1)
            self.assertEqual(line.call_args.args[1:3], ((65, 70), (30, 40)))
            self.assertEqual(text.call_count, 1)

    def test_same_pixels_after_seeking(self):
        def draw(c, u):
            C.rect(c, -5, -7, 10, 14, (0.1, 0.8, 0.3, 1))
        parts = [W.ExplodedPart(draw, (50, 60), (80, 30), label='Top', box=(168, 12, 88, 34)),
                 W.ExplodedPart(draw, (50, 72), (80, 120), label='Base', box=(168, 100, 88, 34))]
        def frame(k):
            ctx = canvas()
            W.exploded(ctx, parts, k, size=12)
            return bytes(ctx.get_target().get_data())
        a, b, c = (frame(k) for k in (0, .68, 1))
        self.assertEqual(len({a, b, c}), 3)
        self.assertEqual([frame(k) for k in (1, .68, 0)], [c, b, a])

    def test_restore_on_failure(self):
        ctx = canvas()
        ctx.translate(4, 2)
        ctx.move_to(4, 7)
        ctx.line_to(22, 35)
        matrix, path = tuple(ctx.get_matrix()), list(ctx.copy_path())
        def fail(c, u):
            c.scale(2, 3)
            c.line_to(1, 1)
            raise RuntimeError('drawing interrupted')
        with self.assertRaisesRegex(RuntimeError, 'interrupted'):
            W.exploded(ctx, [W.ExplodedPart(fail, (0, 0), (10, 10))], .5)
        self.assertEqual(tuple(ctx.get_matrix()), matrix)
        self.assertEqual(list(ctx.copy_path()), path)

    def test_invalid_geometry_and_timing(self):
        for options in [dict(depth=math.inf), dict(arc=(1,)), dict(label='Loose'),
                        dict(box=(1, 1, 50, 10)), dict(label=' ', box=(1, 1, 20, 20)),
                        dict(label='Back', box=(2, 2, -1, 40))]:
            with self.assertRaises(ValueError):
                sample(**options)
        for options in [dict(stagger=1), dict(stagger=-.1), dict(lw=0), dict(size=math.nan)]:
            with self.assertRaises(ValueError):
                W.exploded(canvas(), [sample()], .5, **options)
        with self.assertRaises(ValueError):
            W.exploded(canvas(), [], math.nan)
        with self.assertRaises(TypeError):
            W.exploded(canvas(), [None], .4)
