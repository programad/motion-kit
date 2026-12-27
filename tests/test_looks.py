"""The looks that draw themselves: neon, comic, lines and charts come on by degrees; labels keep apart; card folds and hangs on pins."""
import math, os, re, unittest

import cairo
import numpy as np

from motionkit import comic, core as C, craftlooks, daynight, drafting, finish, fx, lines, look, neon, papercraft, scenes, steady, style, transit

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


class CardFoldsAndHangsOnPins(unittest.TestCase):
    @staticmethod
    def rows(angle, back=None, k=0.25):
        """which rows of the picture a flap of 400 px standing on y = 800 covers, and its brightness"""
        flap = lambda ctx: C.rect(ctx, 600, 400, 700, 400, (1, 1, 1, 1))
        p = steady.picture(lambda ctx, t: papercraft.hinge(ctx, flap, (600, 800), (1300, 800), angle, back=back), 0, k).max(axis=2)
        on = np.nonzero(p[:, int(900 * k)] > 8)[0]
        return (on.min() / k, (on.max() + 1) / k, float(p[on, int(900 * k)].max())) if len(on) else None

    def test_a_flap_folds_on_its_hinge(self):
        self.assertEqual(self.rows(0.0), (400, 800, 255))
        self.assertIsNone(self.rows(math.pi / 2))                                   # edge on
        for deg in (30, 60, 80):
            top, foot, light = self.rows(math.radians(deg))
            self.assertAlmostEqual(foot, 800, delta=4)                              # the hinge stays where it is
            self.assertAlmostEqual(top, 800 - 400 * math.cos(math.radians(deg)), delta=8)
            self.assertLess(light, 250)
        self.assertGreater(self.rows(0.5)[2], self.rows(1.2)[2])                    # darker the further it turns
        top, foot, _ = self.rows(math.pi)
        self.assertEqual((top, foot), (800, 1080))                                  # right over: it lies on the other side

    def test_a_slanted_hinge_keeps_its_line(self):
        a, b = (500, 300), (1100, 700)
        pic = steady.picture(lambda ctx, t: papercraft.hinge(ctx, lambda c: C.line(c, [a, b], (1, 1, 1, 1), 20), a, b, 1.1, dark=0), 0, 0.25)
        self.assertGreater(pic[int(500 * .25), int(800 * .25)].max(), 200)

    def test_the_picture_behind_a_flap_stays_as_light_and_the_other_side_shows(self):
        flap, green = (lambda c: C.rect(c, 600, 400, 700, 400, (1, 0, 0, 1))), (lambda c: C.rect(c, 600, 400, 700, 400, (0, 1, 0, 1)))

        def draw(ctx, t):
            C.rect(ctx, 0, 0, C.W, C.H, (0.5, 0.5, 0.5, 1))
            papercraft.hinge(ctx, flap, (600, 800), (1300, 800), 2.5, back=green)
        p = steady.picture(draw, 0, 0.25)
        self.assertEqual(p[20, 20].tolist(), p[110, 200].tolist())                  # outside it, and where it stood
        self.assertGreater(p[215, 225, 1], p[215, 225, 2] + 80)                     # green, not red, below the hinge

    def test_a_page_opens_without_a_pop(self):
        self.assertAlmostEqual(papercraft.rise(0), math.pi / 2)
        self.assertAlmostEqual(papercraft.rise(1), 0)
        flap = lambda c: craftlooks.paper_layer(c, lambda q: q.rectangle(600, 400, 700, 400), (0.8, 0.4, 0.3, 1))
        self.assertEqual(steady.blobs(lambda ctx, t: papercraft.hinge(ctx, flap, (600, 800), (1300, 800), papercraft.rise(C.lin(t, 0.2, 0.9))), 0, 1.2), [])

    def test_the_limbs_keep_their_lengths_and_a_foot_is_on_the_ground(self):
        dist = lambda j, a, b: math.hypot(j[a][0] - j[b][0], j[a][1] - j[b][1])
        poses = [papercraft.walk(i / 12) for i in range(12)] + [papercraft.wave(0.3), papercraft.bow(0.5), papercraft.bow(1), None]
        for pose in poses:
            j = papercraft.joints(600, pose, 300, 900)
            for side in ('', 'back_'):
                for a, b, bone in (('hip', side + 'knee', 'thigh'), (side + 'knee', side + 'ankle', 'shin'), ('shoulder', side + 'elbow', 'upper'), (side + 'elbow', side + 'hand', 'fore')):
                    self.assertAlmostEqual(dist(j, a, b), papercraft.BONES[bone] * 600)
            ink = steady.ink(lambda ctx, t: papercraft.puppet(ctx, 960, 900, 600, pose, one='ink'), 0, 0.5)
            foot = np.nonzero(ink.max(axis=1) > 0.9)[0].max() * 2
            self.assertAlmostEqual(foot, 900, delta=6)
            m = papercraft.joints(600, pose, 300, 900, face=-1)
            self.assertAlmostEqual(m['hand'][0], 600 - j['hand'][0])                # facing left is the mirror image
        with self.assertRaises(KeyError):
            papercraft.joints(600, dict(wing=3))
        self.assertEqual(papercraft.joints(600, dict(knee=-30)), papercraft.joints(600, dict(knee=0)))   # a knee stops at straight

    def test_a_walking_foot_does_not_slide(self):
        h, travel = 600, papercraft.stride(600)
        at = [travel * u + papercraft.joints(h, papercraft.walk(u))['ankle'][0] for u in np.linspace(0, 0.499, 20)]
        self.assertLess(max(at) - min(at), 4)
        at = [travel * u + papercraft.joints(h, papercraft.walk(u))['back_ankle'][0] for u in np.linspace(0.5, 0.999, 20)]
        self.assertLess(max(at) - min(at), 4)

    def test_the_shadow_falls_down_whichever_way_a_card_is_turned(self):
        def low(turn):
            def draw(ctx, t):
                with C.at(ctx, 960, 540, rot=turn):
                    craftlooks.paper_layer(ctx, lambda c: c.rectangle(-150, -150, 300, 300), (1, 1, 1, 1), 40, turn=turn)
            a = steady.ink(draw, 0, 0.25)
            return a[int(710 * .25), 240] - a[int(370 * .25), 240]
        for turn in (0.0, math.pi / 2, math.pi, -math.pi / 2):
            self.assertGreater(low(turn), 0.1, f'turned {turn:.2f}')

    def test_a_shadow_puppet_lets_the_light_through(self):
        ink = steady.ink(lambda ctx, t: papercraft.puppet(ctx, 960, 900, 700, dict(arm=-40), one='ink'), 0, 1.0)
        x, y = papercraft.joints(700, dict(arm=-40), 960, 900)['hip']
        self.assertLess(ink[int(y - 0.185 * 700), int(x + 0.044 * 700)], 0.5)       # a cut diamond
        self.assertGreater(ink[int(y - 0.21 * 700), int(x + 0.02 * 700)], 0.95)     # and card beside it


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

    def test_contrast_dip_between_the_grid_and_the_flip(self):
        from dataclasses import replace
        sample = daynight.palette(0.5)

        def narrow_dip(tau):
            # Both dips fit between the regular samples and the intentional cut.
            if abs(tau - 0.223) < 0.0001 or abs(tau - 0.777) < 0.0001:
                return replace(sample, ink=sample.paper)
            return sample

        problems = daynight.contrast_problems(narrow_dip)
        self.assertEqual(sorted(p.split(':')[0] for p in problems), ['0.2230', '0.7770'])

    def test_paper_moves_only_when_the_ink_runs_out_of_contrast(self):
        # In this brand even black ink used to dip below 4.5 at the day side of each flip.
        colors = dict(style.DEFAULTS['colors'], paper='#E77D98', ink='#2A2142', soft='#73FA95', accent='#802A47')
        brand = style.Style(dict(style.DEFAULTS, colors=colors))
        was = style.CURRENT
        for tau in (0.223, 0.777):
            p = daynight.palette(tau, brand)
            self.assertGreaterEqual(style.contrast(p.ink, p.paper), daynight.READS)
            self.assertEqual((p.ink, p.paper), (p.colors['ink'], p.colors['paper']))
        self.assertEqual(daynight.palette(0.5, brand).paper, brand.paper)
        self.assertIs(style.CURRENT, was)

    def test_the_midpoint_of_the_cut_keeps_the_original_paper(self):
        # During the cut there is no text. Check the midpoint against the uncorrected paper blend.
        from motionkit import light
        brand = style.Style(style.DEFAULTS)
        self.addCleanup(style.use, style.CURRENT)
        style.use(brand)
        tau = daynight.DUSK_FLIP
        sunlight = light.day(tau)
        day = C.mixc(brand.paper, light._col('dusk'), 0.16 * sunlight.warm * (1 - sunlight.night))
        night = daynight._sunk(C.mixc(scenes.tone('night'), brand.ink, 0.62))
        np.testing.assert_allclose(daynight.palette(tau).paper, C.mixc(day, night, 0.5), atol=1e-12)

    def test_ink_and_paper_with_the_same_extreme_tone(self):
        for v in (0.0, 1.0):
            tone = (v, v, v, 1.0)
            ink = daynight.legible(tone, tone)
            self.assertGreaterEqual(style.contrast(ink, tone), daynight.READS)

    def test_flip_edges_are_checked_once_even_when_the_grid_hits_them(self):
        for n in (7, 1000):
            with self.subTest(n=n):
                seen = []
                sample = daynight.palette(0.5)

                def observe(tau):
                    self.assertFalse(daynight.flipping(tau))
                    seen.append(round(tau, 12))
                    return sample

                daynight.contrast_problems(observe, n)
                checked = set(seen)
                self.assertEqual(len(seen), len(checked))
                self.assertTrue({0.207, 0.223, 0.777, 0.793}.issubset(checked))
                for _, tau in daynight.HOURS:
                    self.assertIn(round(tau, 12), checked)
                for i in range(n):
                    if not daynight.flipping(i / n):
                        self.assertIn(round(i / n, 12), checked)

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


class TransitMap(unittest.TestCase):
    def setUp(self):
        self.addCleanup(style.use, style.CURRENT)
        style.load(os.path.join(scenes.ROOT, 'styles', 'transit-map', 'brand.json'))

    def angles(self, points):
        return [math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) for a, b in zip(points, points[1:])]

    def test_a_route_only_runs_at_45_degrees_and_passes_its_points(self):
        rng = np.random.default_rng(5)
        for _ in range(200):
            want = [tuple(map(float, p)) for p in np.cumsum(rng.integers(1, 6, (4, 2)) * [1, rng.choice([-1, 1])], axis=0)]
            got = transit.octilinear(want)
            for d in self.angles(got):
                self.assertAlmostEqual(d / 45, round(d / 45), 6)
            from shapely.geometry import LineString, Point
            for p in want:
                self.assertLess(LineString(got).distance(Point(p)), 1e-6)
            self.assertLess(max(transit._turn(a, b, c) for a, b, c in zip(got, got[1:], got[2:])) if len(got) > 2 else 0, math.pi / 2 + 1e-6)

    def test_lines_side_by_side_keep_their_gap_round_a_bend(self):
        from shapely.geometry import LineString
        way = [(0, 0), (500, 0), (900, 400), (900, 900)]
        a, b = (LineString(transit.rounded(transit.beside(way, d), 90, d, step=2)) for d in (0, 26))
        gaps = [a.distance(b.interpolate(i / 50, normalized=True)) for i in range(51)]
        self.assertLess(max(gaps) - min(gaps), 0.3)
        self.assertAlmostEqual(gaps[25], 26, delta=0.3)

    def test_lines_that_share_a_stretch_get_a_lane_each(self):
        N = transit.Net(cell=100, at=(200, 200))
        for name, pts in (('a', [(0, 0), (8, 0)]), ('b', [(8, 0), (2, 0), (0, 2)]), ('c', [(1, 3), (4, 0), (10, 0)])):       # b comes the other way
            N.line(name, 'primary', pts)
        rows = {n: next(p[1] for p, q in zip(pts, pts[1:]) if abs(p[1] - q[1]) < 1e-6) for n, pts in N.layout()['straight'].items()}
        self.assertEqual(len({round(v) for v in rows.values()}), 3)
        with self.assertRaises(ValueError):
            transit.Net().line('a', 'primary', [(0, 0), (4, 0)], lane=0).line('b', 'accent', [(1, 0), (4, 0)], lane=0).layout()

    def test_the_review_map_is_a_good_map(self):
        self.assertEqual(transit.sample().check(), [])

    def test_names_never_touch_or_the_map_says_so(self):
        rng = np.random.default_rng(11)
        words_ = 'Alder Birchgate Cedar Dogwood Elm Hazel Linden Rowan Willow Oak'.split()
        drawn = 0
        for i in range(25):
            N = transit.Net(cell=110, at=(160, 200))
            for name, col in (('one', 'primary'), ('two', 'secondary'), ('three', 'accent')):
                y0, y1 = rng.integers(0, 7, 2)
                N.line(name, col, [(0, int(y0)), (int(rng.integers(3, 6)), int(y0)), (14, int(y1))])
            for j, x in enumerate(range(1, 14, 3)):              # the points of the grid that the first line passes
                grid = N.lines['one']['grid']
                p, q = next((p, q) for p, q in zip(grid, grid[1:]) if p[0] <= x <= q[0])
                N.station(words_[j] + ' Street' * (j % 2), (x, p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0])))
            try:
                N.layout()
            except ValueError as e:
                self.assertRegex(str(e), 'name|names|lanes')
                continue
            drawn += 1
            self.assertEqual(N.check(), [])
        self.assertGreater(drawn, 15)

    def test_every_word_of_a_map_stays_in_the_picture(self):
        said = words(lambda ctx: transit.sample().draw(ctx))
        self.assertGreaterEqual(len(said), 19 + 6)
        LabelsKeepApart.assertClear(self, [w for w in said if w[4] != 'legend'], (40, 40, C.W - 40, C.H - 40))

    def test_a_train_waits_at_its_stations_and_ends_at_the_last(self):
        N = transit.sample()
        us = [N.ride('Words', i / 30) for i in range(900)]
        self.assertTrue(all(b >= a - 1e-9 for a, b in zip(us, us[1:])))
        self.assertEqual((us[0], us[-1]), (0.0, 1.0))
        for u, _ in N.stops('Words')[1:-1]:
            self.assertGreaterEqual(sum(abs(v - u) < 1e-6 for v in us), 12)

    def test_a_wrong_map_is_told(self):
        N = transit.Net().line('a', 'primary', [(0, 0), (4, 0)])
        for bad in (lambda: N.line('a', 'accent', [(0, 1), (2, 1)]), lambda: N.station('x', (1, 0), side='up'), lambda: transit.Net().layout(),
                    lambda: transit.octilinear([(0, 0)]), lambda: transit.octilinear([(0, 0), (0, 0)]), lambda: N.station('far', (2, 5)).layout()):
            with self.assertRaises(ValueError):
                bad()


class Drafting(unittest.TestCase):
    def setUp(self):
        self.addCleanup(style.use, style.CURRENT)
        style.load(os.path.join(scenes.ROOT, 'styles', 'blueprint', 'brand.json'))
        self.ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, C.W, C.H))

    def test_a_value_stands_off_the_part_and_reads_from_below_or_the_right(self):
        for ang in range(0, 360, 15):
            a = (900, 500)
            b = (900 + 300 * math.cos(math.radians(ang)), 500 + 300 * math.sin(math.radians(ang)))
            for off in (70, -70):
                q = drafting.dimension(self.ctx, a, b, '300 mm', off=off)
                self.assertGreater(q[1][0] - q[0][0], -1e-6)                                    # never upside down
                mid = (sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4)
                self.assertAlmostEqual(math.dist(mid, (900 + (b[0] - 900) / 2, 500 + (b[1] - 500) / 2)), 70, 3)

    def test_a_value_too_wide_for_its_gap_leaves_the_line(self):
        q = drafting.dimension(self.ctx, (500, 500), (540, 500), '4 mm', off=70, size=24)
        self.assertGreater(min(p[1] for p in q), 570 + 4)                                     # beyond the line, which is at 570
        with self.assertRaises(ValueError):
            drafting.dimension(self.ctx, (5, 5), (5, 5), '0')
        with self.assertRaises(ValueError):
            drafting.chain(self.ctx, [(0, 0), (100, 0)], ['1', '2'])

    def test_leaders_never_cross_and_their_numbers_keep_apart(self):
        from shapely.geometry import LineString
        rng = np.random.default_rng(2)
        for _ in range(40):
            marks = [((float(x), float(y)), str(i)) for i, (x, y) in enumerate(rng.uniform((600, 200), (1300, 900), (9, 2)))]
            to = drafting.leaders(self.ctx, marks, left=300, right=1600)
            self.assertEqual(len(to), 9)
            ways = [LineString([p, to[n]]) for p, n in marks]
            self.assertFalse(any(a.crosses(b) for i, a in enumerate(ways) for b in ways[i + 1:]))
            for x in (300, 1600):
                ys = sorted(p[1] for p in to.values() if p[0] == x)
                self.assertTrue(all(b - a > 50 for a, b in zip(ys, ys[1:])))

    def test_the_words_of_both_sheets_keep_apart(self):
        said = words(drafting.blueprint)
        self.assertIn('104 mm', [w[4] for w in said])
        LabelsKeepApart.assertClear(self, said)
        style.load(os.path.join(scenes.ROOT, 'styles', 'patent-drawing', 'brand.json'))
        LabelsKeepApart.assertClear(self, words(drafting.patent))

    def test_a_curve_passes_its_points_and_a_corner_stays(self):
        got = drafting.smooth(drafting.UPPER)
        for p in drafting.UPPER:
            self.assertLess(min(math.dist(p[:2], q[:2]) for q in got), 1e-9)
        self.assertEqual(sum(q[2] for q in got), 2)
        self.assertEqual(drafting.smooth(drafting.WHEEL), [(*p[:2], True) for p in drafting.WHEEL])

    def test_a_cut_face_stays_in_its_part_and_dots_on_the_dark_side(self):
        def ink(draw):
            sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 800, 800)
            draw(cairo.Context(sf)); sf.flush()
            return np.ndarray((800, 800, 4), np.uint8, sf.get_data())[..., 3] > 60
        box = lambda c: lambda: c.rectangle(200, 200, 400, 400)
        cut = ink(lambda c: drafting.cut(c, box(c)))
        self.assertGreater(cut[200:600, 200:600].mean(), 0.05)
        cut[198:602, 198:602] = False
        self.assertFalse(cut.any())
        dots = ink(lambda c: drafting.stipple(c, box(c)))
        self.assertGreater(dots[400:600, 400:600].sum(), 20 * max(1, dots[200:400, 200:400].sum()))

    def test_the_sheet_folds_and_bleeds_but_stays_where_it_is(self):
        fr = np.zeros((1080, 1920, 4), np.uint8); fr[..., :3] = (150, 80, 30); fr[..., 3] = 255
        fr[500:504, 300:900, :3] = 240
        soft = finish.feather(fr, amount=0.5)
        self.assertGreater(int(soft[505, 600, 0]), 150)                                        # light has crept beside the line
        self.assertTrue((soft[200:300, 200:300] == fr[200:300, 200:300]).all())
        np.testing.assert_array_equal(finish.folds(fr, 0.0), finish.folds(fr, 3.0))
        self.assertLess(np.abs(finish.folds(fr).astype(int) - fr)[:, 600:800].mean(), 8)


if __name__ == '__main__':
    unittest.main()
