"""The looks that draw themselves: neon, comic, lines and charts come on by degrees."""
import os, unittest

import numpy as np

from motionkit import comic, core as C, craftlooks, daynight, fx, lines, look, neon, scenes, steady, style

style.load(os.path.join(scenes.ROOT, 'examples', 'blank', 'brand.json'))


class ComesOnByDegrees(unittest.TestCase):
    def test_neon_and_comic(self):
        self.assertEqual(neon.check(verbose=False) + comic.check(verbose=False), [])

    def test_a_line_does_not_start_as_a_dot_as_wide_as_the_pen(self):
        path = lambda ctx: lambda: (ctx.move_to(400, 500), ctx.line_to(1400, 500))
        size = lambda k: (steady.picture(lambda ctx, t: lines.draw_on(ctx, path(ctx), k, 'accent', 60), 1.0, 1.0).max(axis=2) > 40).sum()
        self.assertLess(size(0.002), 60)
        self.assertGreater(size(1.0), 55 * 1000)                      # and at the end it is as wide as asked

    def test_a_written_word_ends_as_it_stays(self):
        pic = lambda k: steady.picture(lambda ctx, t: lines.write_on(ctx, 'AÇÃO', 960, 600, 200, k, 'accent', lw=20), 1.0, 0.5)
        self.assertLess(np.abs(pic(0.99) - pic(1.0)).max(), 60)

    def test_the_last_label_of_a_chart_fades_in_and_moves_no_other(self):
        ink, loud = (1, 1, 1, 1), look.S().col('accent')
        pic = lambda k: steady.picture(lambda ctx, t: craftlooks.editorial_chart(
            ctx, (200, 200, 1400, 500), [('one', (1, 5)), ('two', (2, 5.2)), ('three', (0, 5.1))], 'a test', k, 6, ink, ink, loud), 1.0, 0.5)
        early, late, end = pic(0.5), pic(0.985), pic(1.0)
        rest = (slice(0, 540), slice(700, 960))                      # where the labels stand
        self.assertGreater(np.abs(end - early)[rest].max(), 100)       # the third is not there half way
        self.assertLess(np.abs(end - late)[rest].mean(), 1.0)
        was = early[rest].max(axis=2) > 200
        self.assertGreater((end[rest].max(axis=2)[was] > 150).mean(), 0.95)     # the two others have not moved


class GlitchOnAHit(unittest.TestCase):
    frame = np.random.default_rng(5).integers(0, 255, (270, 480, 4), np.uint8)

    def test_one_call_is_one_hit(self):
        for t in (0.0, 1.99, 2.3, 9.0):
            self.assertIs(fx.glitch_hit(self.frame, t, 2.0), self.frame)            # untouched before and after
        first, again = (fx.glitch_hit(self.frame, 2.0, 2.0) for _ in range(2))
        np.testing.assert_array_equal(first, again)                                 # the same pixels in every render
        self.assertTrue((first != self.frame).any())
        self.assertTrue((first != fx.glitch_hit(self.frame, 5.0, 5.0)).any())       # another hit, other bands

    def test_whole_rows_are_shoved_and_the_split_parts_the_colours(self):
        rows = lambda fr: (fr != self.frame).any(axis=(1, 2))
        self.assertTrue(0 < rows(fx.glitch_hit(self.frame, 2.0, 2.0)).sum() < 200)  # bands, not the whole picture
        grey = np.repeat(self.frame[..., :1], 4, axis=2)
        parted = lambda split: (np.ptp(fx.glitch_hit(grey, 2.0, 2.0, split=split)[..., :3].astype(int), axis=2) > 0).any()
        self.assertFalse(parted(0.0))
        self.assertTrue(parted(0.15))


class HoursOfTheDay(unittest.TestCase):
    def test_the_ink_flips_at_night_and_always_reads(self):
        day, night = daynight.palette(0.5), daynight.palette(0.0)
        self.assertGreater(style.luminance(day.paper), style.luminance(day.ink))
        self.assertLess(style.luminance(night.paper), style.luminance(night.ink))
        self.assertEqual(daynight.contrast_problems(), [])
        self.assertEqual([n for n, tau in daynight.HOURS if daynight.flipping(tau)], [])

    def test_the_brand_comes_back(self):
        was = style.CURRENT
        with daynight.at(0.9, place=True) as s:
            self.assertIs(style.CURRENT, s)
            self.assertNotEqual(s.paper, was.paper)
        self.assertIs(style.CURRENT, was)

    def test_lamps_come_on_one_by_one(self):
        self.assertEqual(daynight.lamp_problems(), [])

    def test_a_lit_window_keeps_its_light_while_the_walls_sink(self):
        from motionkit import buildings
        noon = buildings._warm()
        with daynight.at(0.9, place=True):
            np.testing.assert_allclose(buildings._warm(), noon)


if __name__ == '__main__':
    unittest.main()
