"""True isometric box placement, including scenes with no valid whole-box paint order."""
import itertools
import math
import unittest

import cairo
import numpy as np

from motionkit import core, iso, style


PAIR = [((0, 2, 0), (1, 6, 1), 'primary'), ((1, 0, 0), (2, 3, 1), 'secondary')]
CYCLE = [((0, 0, 1), (1, 2, 2), 'primary'), ((1, 0, 0), (2, 1, 2), 'secondary'),
         ((0, 1, 0), (2, 2, 1), 'accent')]


def front(boxes, x, y):
    """Intersect the ray (x + z, y + z, z) with each solid and take the highest exit."""
    hits = []
    for (l, t, b), (r, d, h), colour in boxes:
        enter = max(l - x, t - y, b)
        exits = r - x, d - y, h
        leave = min(exits)
        if leave > enter:
            hits.append((leave, colour, exits.index(leave)))
    return max(hits) if hits else None


class IsometricBoxes(unittest.TestCase):
    def setUp(self):
        self.addCleanup(style.use, style.CURRENT)
        self.brand = style.use(style.Style(style.DEFAULTS))
        self.surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 360, 360)
        self.ctx = cairo.Context(self.surface)

    def test_three_equal_axes_at_120_degrees(self):
        cam = iso.camera(14, 18, 40)
        self.assertEqual(cam.p((0, 0, 0)), (14, 18))
        unit = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
        for p, angle in zip(unit, (30, 150, -90)):
            x, y = cam.p(p)
            self.assertAlmostEqual(math.hypot(x - 14, y - 18), 40)
            self.assertAlmostEqual(math.degrees(math.atan2(y - 18, x - 14)), angle)
        self.assertAlmostEqual(cam.depth(unit[0]), cam.depth(unit[2]))

    def test_wall_in_front_despite_smaller_centre_depth(self):
        # These points project to the same place. The wall of the shorter box is nearer.
        cam = iso.camera(250, 35, 40)
        p = (1, 2.5, 0.25)
        q = (1.5, 3, 0.75)
        self.assertLess(math.dist(cam.p(p), cam.p(q)), 1e-10)
        self.assertGreater(cam.depth(q), cam.depth(p))
        faces = iso.draw(self.ctx, 250, 35, 40, reversed(PAIR))
        self.assertEqual(set(faces[0]), {'top', 'front', 'right'})
        self.assertEqual(faces[0]['right'][0], cam.p((1, 3, 0)))
        x, y = map(int, cam.p(q))
        self.assertColour(x, y, self.brand.secondary)

    def assertColour(self, x, y, rgba):
        self.surface.flush()
        data = np.frombuffer(self.surface.get_data(), dtype='=u4').reshape(360, 360)
        value = int(data[y, x])
        self.assertEqual(value >> 24, 255)
        for channel, shift in zip(rgba, (16, 8, 0)):
            self.assertAlmostEqual((value >> shift) & 255, 255 * channel, delta=1)

    def test_cycle_matches_rays_in_every_input_order(self):
        unit = 70
        first = None
        for order in itertools.permutations(CYCLE):
            surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 360, 360)
            iso.draw(cairo.Context(surface), 180, 180, unit, order)
            surface.flush()
            pixels = bytes(surface.get_data())
            if first is None:
                first = pixels
            self.assertTrue(pixels == first, 'input order changed antialiased pixels')
            self.surface = surface
        # Probe the interiors. Vary both axes independently. Exclude samples within
        # two pixels of any possible edge, where partial coverage is correct.
        checked = set()
        for px, py in itertools.product(range(18, 350, 9), repeat=2):
            u = (px + 0.5 - 180) / (math.sqrt(3) * unit)
            v = (py + 0.5 - 180) / unit
            x, y = v + u, v - u
            if min(abs(k - round(k)) for k in (x, y, x - y)) < 0.05:
                continue
            hit = front(CYCLE, x, y)
            if hit:
                _, colour, face = hit
                checked.add((colour, face))
                c = self.brand.col(colour)
                tones = (core.mixc(c, self.brand.ink, 0.1), c, core.mixc(c, self.brand.paper, 0.14))
                self.assertColour(px, py, tones[face])
        self.assertGreaterEqual(len(checked), 6)

    def test_voxels_are_order_independent_and_can_touch(self):
        boxes = [(p, tuple(x + 1 for x in p), 'primary')
                 for p in itertools.product(range(5), repeat=3)]
        submitted = list(reversed(boxes))
        plan = iso._plan(submitted)
        self.assertEqual(len(plan), 125)
        self.assertFalse(any(clip for _, clip in plan))
        expected = sorted([b[0] for b in boxes], key=lambda p: (sum(p), p))
        self.assertEqual([submitted[i][0] for i, _ in plan], expected)
        with self.assertRaises(ValueError):
            iso.draw(self.ctx, 120, 70, 20, [boxes[0], boxes[0]])

    def test_rejects_invalid_geometry_before_paint(self):
        bad = [((1, 2.5, 0.4), (3, 3, 1), 'primary'), ((0, 0, 0), (0, 1, 1), 'primary'),
               ((0, 0, 0), (1, 1, math.inf), 'primary'), ((4, 4, 4), (5, 5, 5), (1, 0, 0, 0.5))]
        for extra in bad:
            with self.assertRaises(ValueError):
                iso.draw(self.ctx, 110, 40, 20, PAIR + [extra])
        for unit in (0, -1, math.nan):
            with self.assertRaises(ValueError):
                iso.camera(0, 0, unit)
        self.assertFalse(any(bytes(self.surface.get_data())))

    def test_preserves_context_and_caller_clip(self):
        ctx = self.ctx
        ctx.rectangle(10, 10, 160, 320)
        ctx.clip()
        ctx.move_to(7, 9)
        ctx.line_to(8, 11)
        state = list(ctx.copy_path()), ctx.clip_extents(), ctx.get_fill_rule()
        iso.draw(ctx, 180, 180, 60, CYCLE)
        self.assertEqual((list(ctx.copy_path()), ctx.clip_extents(), ctx.get_fill_rule()), state)
        self.surface.flush()
        data = np.frombuffer(self.surface.get_data(), dtype='=u4').reshape(360, 360)
        self.assertTrue(data[:, :170].any())
        self.assertFalse(data[:, 170:].any())
        self.assertEqual(iso.draw(ctx, 10, 10, 12, []), [])

    def test_opaque_faces_stay_solid_at_half_pixel_seams(self):
        ctx = self.ctx
        ctx.translate(0.5, 0.25)
        ctx.scale(1.5, 1.5)
        iso.draw(ctx, 120, 120, 60, [((0, 0, 0), (1, 1, 1), 'primary')])
        self.surface.flush()
        alpha = np.frombuffer(self.surface.get_data(), dtype='=u4').reshape(360, 360) >> 24
        # The vertical seam cuts exactly through a column of pixel centres.
        self.assertGreaterEqual(int(alpha[193:228, 180].min()), 248)

    def test_cyclic_cut_hides_the_background_on_a_transformed_canvas(self):
        ctx = self.ctx
        ctx.set_dash([4, 4])
        ctx.translate(0.25, 0.75)
        ctx.scale(2, 2)
        iso.draw(ctx, 90, 90, 40, CYCLE)
        self.surface.flush()
        alpha = np.frombuffer(self.surface.get_data(), dtype='=u4').reshape(360, 360) >> 24
        # The red beam crosses the yellow beam well inside the silhouette.
        self.assertLess(np.count_nonzero(alpha[165:222, 92:140] < 248), 5)
        self.assertEqual(ctx.get_dash()[0], (4.0, 4.0))

    def test_pixel_art_has_no_partial_coverage(self):
        self.ctx.set_antialias(cairo.ANTIALIAS_NONE)
        iso.draw(self.ctx, 180.5, 180.25, 79, CYCLE)
        self.surface.flush()
        alpha = np.frombuffer(self.surface.get_data(), dtype='=u4').reshape(360, 360) >> 24
        self.assertEqual(set(np.unique(alpha)), {0, 255})
