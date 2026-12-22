"""The card machine, the receipt that rises out of it, the drift of receipts and the coiled cord."""
import os, sys, unittest

import cairo
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from motionkit import core as C, lines, style, widgets as W

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ink_box(draw, w=800, h=800):
    """the box (x0, y0, x1, y1) of what draw(ctx) paints on an empty picture"""
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    draw(cairo.Context(surf))
    a = np.ndarray((h, w, 4), np.uint8, surf.get_data())[..., 3] > 40
    ys, xs = np.where(a.any(1))[0], np.where(a.any(0))[0]
    return xs[0], ys[0], xs[-1] + 1, ys[-1] + 1


class Paying(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        style.load(os.path.join(ROOT, 'examples', 'blank', 'brand.json'))

    def test_a_rising_receipt_stays_in_its_slot_and_only_grows_upwards(self):
        tops = []
        for k in (0.3, 0.6, 1.0):
            x0, y0, x1, y1 = ink_box(lambda c: W.receipt(c, 300, 200, 200, 400, 'Shop', [('Tea', '2')], 2, k=k, up=True))
            self.assertAlmostEqual(y1, 600, delta=2)
            tops.append(y0)
        self.assertGreater(tops[0], tops[1])
        self.assertGreater(tops[1], tops[2])

    def test_the_machine_gives_the_middle_of_its_slot(self):
        for rot in (0.0, 0.3):
            got = []
            x0, y0, x1, y1 = ink_box(lambda c: got.append(W.card_machine(c, 400, 700, 240, 'PAID', '12.00', rot=rot)))
            (sx, sy), = got
            self.assertTrue(x0 < sx < x1 and y0 - 2 <= sy < y0 + 60, (rot, sx, sy, (x0, y0, x1, y1)))

    def test_a_drift_lies_on_its_floor(self):
        for h in (60, 200):
            x0, y0, x1, y1 = ink_box(lambda c: W.receipt_drift(c, 80, 720, 700, h, full=200))
            self.assertLessEqual(y1, 712)

    def test_a_cord_starts_and_ends_where_it_is_plugged_in(self):
        P = None
        def draw(c):
            nonlocal P
            P = lines.coil(c, (100, 300), (700, 300), sag=90)
        x0, y0, x1, y1 = ink_box(draw)
        self.assertEqual((P(0), P(1)), ((100, 300), (700, 300)))
        self.assertAlmostEqual(x0, 97, delta=4)
        self.assertAlmostEqual(x1, 703, delta=4)


if __name__ == '__main__':
    unittest.main()
