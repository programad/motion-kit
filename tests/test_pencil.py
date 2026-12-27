"""Object-locked coloured pencil fills on small in-memory surfaces."""
from pathlib import Path
import math
import random
import unittest

import cairo
import numpy as np
from motionkit import core as C, look, manners, style

BRAND = Path(__file__).resolve().parents[1] / 'styles' / 'coloured-pencil' / 'brand.json'


class PencilTests(unittest.TestCase):
    def setUp(self):
        prev, clock = style.CURRENT, (C.RS, C.T, C.ZOOM)
        def restore():
            style.use(prev)
            C.RS, C.T, C.ZOOM = clock
        self.addCleanup(restore)
        C.RS, C.T, C.ZOOM = 1.0, 0.0, 1.0
        self.s = style.load(str(BRAND))

    def sample(self, shift=0, move=False, fill='primary', w=144, h=144, edge=False):
        sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 224, 188)
        ctx = cairo.Context(sf)
        if move:
            ctx.translate(shift, 0)
        off = 12 if move else 12 + shift
        look.block(ctx, lambda: ctx.rectangle(off, 12, w, h), fill, outline=edge)
        sf.flush()
        pixels = np.frombuffer(sf.get_data(), dtype=np.uint32).reshape(188, 224)
        return pixels.copy()

    def test_recipe_and_tile(self):
        self.assertEqual(self.s.manner, 'pencil')
        self.assertIn('pencil', manners.MANNERS)
        self.assertGreaterEqual(style.contrast(self.s.bg, self.s.ink), 4.5)
        state = random.getstate()
        tile = manners._pencil_tile()
        self.sample()
        self.assertIs(tile, manners._pencil_tile())
        self.assertEqual(random.getstate(), state)
        self.assertEqual((tile.get_width(), tile.get_height()), (192, 192))
        self.assertEqual(tile.get_format(), cairo.FORMAT_A8)

    def test_detail_and_transparency(self):
        for colour in ['ink', 'paper', 'bg', (0.2, 0.6, 0.7, 0.5)]:
            a = self.sample(fill=colour)
            self.assertEqual(len(np.unique(a[12:156, 12:156])), 1)
            self.assertEqual(int(a[80, 80]) >> 24, 128 if isinstance(colour, tuple) else 255)
        self.assertEqual(len(np.unique(self.sample(w=4)[12:156, 12:16])), 1)

    def test_motion_and_seek(self):
        source = self.sample()[12:156, 12:156]
        self.assertGreater(len(np.unique(source)), 24)
        for t, shift in [(0.75, 33), (9.0, 17), (1.3, 0), (0.75, 33)]:
            C.T = t
            for move in (False, True):
                actual = self.sample(shift, move)[12:156, 12 + shift:156 + shift]
                np.testing.assert_array_equal(actual, source)

    def test_shade_pass(self):
        shaded = self.sample()
        self.s.manner_opts['shade'] = 0
        first = self.sample()
        np.testing.assert_array_equal(shaded[15:44, 15:44], first[15:44, 15:44])
        self.assertGreater(np.count_nonzero(shaded[112:144, 112:144] != first[112:144, 112:144]), 180)
        self.assertLess(np.mean((shaded[112:144, 112:144] >> 8) & 255),
                        np.mean((first[112:144, 112:144] >> 8) & 255))

    def test_clip_and_outline(self):
        a = self.sample()
        self.assertEqual(np.count_nonzero(a[:12]), 0)
        self.assertEqual(np.count_nonzero(a[:, :12]), 0)
        self.assertEqual(np.count_nonzero(a[156:]), 0)
        self.assertGreater(np.count_nonzero(a != self.sample(edge=True)), 0)
        sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 120, 120)
        ctx = cairo.Context(sf)
        ctx.set_line_width(6.25)
        look.block(ctx, lambda: ctx.arc(60, 60, 46, 0, math.tau), 'secondary')
        self.assertEqual(ctx.get_line_width(), 6.25)
        self.assertFalse(ctx.has_current_point())
        self.assertEqual(ctx.clip_extents(), (0, 0, 120, 120))
        sf.flush()
        px = np.frombuffer(sf.get_data(), dtype=np.uint32).reshape(120, 120)
        self.assertEqual(int(px[18, 18]), 0)
        self.assertEqual(int(px[60, 60]) >> 24, 255)
