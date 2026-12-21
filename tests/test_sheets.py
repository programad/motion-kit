"""A tall sheet is cut into short, wide parts between its rows (docs/RULES.md, Process)."""
import os
import tempfile
import unittest

import cairo

from motionkit import sheets


def tall(path, rows=6, w=600, th=150, label=18, gap=30):
    """a sheet of `rows` pictures with a label 8 px under each; returns its height"""
    h = gap + rows * (th + 8 + label + gap)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(s)
    ctx.set_source_rgb(0.1, 0.1, 0.1); ctx.paint()
    ctx.set_source_rgb(0.9, 0.5, 0.2)
    for i in range(rows):
        y = gap + i * (th + 8 + label + gap)
        ctx.rectangle(20, y, 400, th); ctx.rectangle(20, y + th + 8, 90, label)
    ctx.fill()
    s.write_to_png(path)
    return h


class Split(unittest.TestCase):
    def test_parts_are_wide_and_nothing_is_lost(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'sheet.png')
            h = tall(p)
            parts = [cairo.ImageSurface.create_from_png(q) for q in sheets.split(p, 0.75)]
            self.assertGreater(len(parts), 1)
            self.assertEqual(sum(s.get_height() for s in parts), h)
            for s in parts:
                self.assertLessEqual(s.get_height(), 600 * 0.75)
                self.assertEqual(s.get_width(), 600)

    def test_a_label_stays_with_its_picture(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'sheet.png')
            h = tall(p)
            s = cairo.ImageSurface.create_from_png(p)
            import numpy as np
            img = np.ndarray((h, 600, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
            row = 150 + 8 + 18 + 30
            for y in sheets.cuts(h, 600, sheets.bands(img), 0.75):
                self.assertGreater((y - 30) % row, 150 + 8 + 18 - 1)            # below a label, above the next picture

    def test_a_wide_sheet_is_left_alone(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'sheet.png')
            tall(p, rows=1)
            self.assertEqual(sheets.split(p), [p])


if __name__ == '__main__':
    unittest.main()
