"""The looks that draw themselves: neon, comic, lines and charts come on by degrees; labels keep apart."""
import os, re, unittest

import cairo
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


def words(draw):
    """[(x0, y0, x1, y1, text)] of every line of type that draw(ctx) writes, in the film's px"""
    C.LOG, old = [], C.LOG
    try:
        draw(cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, C.W, C.H)))
        return C.LOG
    finally:
        C.LOG = old


class LabelsKeepApart(unittest.TestCase):
    INK = (0, 0, 0, 1)

    def assertClear(self, said, room=(0, 0, C.W, C.H)):
        for i, a in enumerate(said):
            self.assertTrue(a[0] >= room[0] and a[1] >= room[1] and a[2] <= room[2] and a[3] <= room[3], f'{a} leaves {room}')
            for b in said[i + 1:]:
                self.assertFalse(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3], f'{a[4]!r} lies on {b[4]!r}')

    def chart(self, ctx, series, top=50, box=(200, 200, 1400, 500), source='a test'):
        return craftlooks.editorial_chart(ctx, box, series, source, 1, top, self.INK, self.INK, self.INK)

    def test_spots_stay_near_apart_and_in_order(self):
        rng = np.random.default_rng(3)
        for _ in range(300):
            n = int(rng.integers(1, 10))
            want = rng.uniform(100, 500, n).tolist()
            got = craftlooks.label_spots(want, 100, 500, 40)
            rank = np.argsort(want, kind='stable')
            self.assertTrue((np.diff(np.array(got)[rank]) >= 40 - 1e-6).all())
            self.assertTrue(100 - 1e-6 <= min(got) and max(got) <= 500 + 1e-6)
        self.assertEqual(craftlooks.label_spots([120, 400, 250], 100, 500, 40), [120, 400, 250])       # with room nobody moves
        np.testing.assert_allclose(craftlooks.label_spots([300, 300, 300], 100, 500, 40), [260, 300, 340])  # a crowd opens both ways
        with self.assertRaises(ValueError):
            craftlooks.label_spots([1] * 9, 0, 100, 40)

    def test_labels_of_any_lines_never_overlap_or_leave_the_chart(self):
        rng = np.random.default_rng(8)
        names = 'Oak Birch Cedar Dogwood Elm Hazel Linden Rowan Willow-by-the-water'.split()
        cases = [[(n, (5, 30)) for n in names], [(n, (5, 0)) for n in names], [(n, (5, 50)) for n in names]]
        cases += [[(n, rng.uniform(0, 50, 4).round(1).tolist()) for n in names[:int(rng.integers(1, 10))]] for _ in range(20)]
        for series in cases:
            said = words(lambda ctx: self.chart(ctx, series))
            labels = [w for w in said if any(w[4].startswith(n + ' ') for n, _ in series)]
            self.assertEqual(len(labels), len(series))
            self.assertClear(said)
            self.assertClear(labels, (200, 180, 1600, 720))

    def test_long_numbers_are_whole_and_stay_in_the_box(self):
        series = [('Road', (900000, 1234567)), ('Ferry', (100, 1234000.5))]
        said = words(lambda ctx: self.chart(ctx, series, 2000000))
        self.assertClear(said)
        self.assertIn('Road 1,234,567', [w[4] for w in said])                       # not 1.23457e+06
        self.assertLessEqual(max(w[2] for w in said), 1600)
        bars = words(lambda ctx: craftlooks.editorial_bars(ctx, (200, 200, 560, 190), [('A rather long name', 1284500), ('Short', 12.5)],
                                                           1500000, 1, self.INK, self.INK, self.INK, 'a source ' * 12))
        self.assertLessEqual(max(w[2] for w in bars), 762)
        self.assertGreaterEqual(min(w[0] for w in bars), 198)

    def test_a_small_chart_and_a_crowded_pictogram_keep_their_words_apart(self):
        for h in (40, 60, 100, 110):
            self.assertClear(words(lambda ctx: self.chart(ctx, [('Road', (1, 2))], box=(200, 200, 900, h))))
        self.assertClear(words(lambda ctx: craftlooks.pictogram_rows(
            ctx, (200, 200, 900, 160), [(n, 5) for n in 'Oak Birch Elm Hazel Rowan Alder Linden'.split()], 2, lambda *a: None, self.INK, self.INK, 30)))

    def test_every_number_comes_from_the_data(self):
        series = [('Road', (8, 11, 15.5)), ('Ferry', (6, 9, 11))]
        fine = {8, 11, 15.5, 6, 9} | {20 * f for f in (0, .25, .5, .75, 1)}
        said = [w[4] for w in words(lambda ctx: self.chart(ctx, series, 20))]
        self.assertTrue({float(n) for w in said for n in re.findall(r'[0-9.]+', w)} <= fine)
        self.assertTrue(any(w.startswith('SOURCE: ') for w in said))

    def test_callouts_keep_off_lines_labels_each_other_and_the_edge(self):
        rng = np.random.default_rng(4)
        for _ in range(25):
            series = [(n, rng.uniform(0, 50, 5).tolist()) for n in ('Oak', 'Birch', 'Elm')]
            at = {}

            def draw(ctx):
                made = at['made'] = self.chart(ctx, series, box=(120, 80, 1700, 860))
                at['notes'] = [craftlooks.annotate(ctx, made['lines'][i][j], say, off, self.INK, made)
                               for i, j, say, off in ((0, 4, 'the last of it', (90, -50)), (1, 2, 'half way there', (-120, -40)), (2, 0, 'where it began', (-200, 60)))]
            said = words(draw)
            self.assertClear(said)
            for x, y, w, h in at['notes']:
                for line in at['made']['lines']:
                    for p, q in zip(line, line[1:]):
                        for k in np.linspace(0, 1, 60):
                            px, py = p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k
                            self.assertFalse(x < px < x + w and y < py < y + h, 'a line runs through a callout')
        self.assertClear(words(lambda ctx: craftlooks.annotate(ctx, (1850, 40), 'in the corner', (80, -60), self.INK)))
        with self.assertRaises(ValueError):
            craftlooks.annotate(cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 9, 9)), (900, 500), 'too many words ' * 12, (80, -60), self.INK)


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
