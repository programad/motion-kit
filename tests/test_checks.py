"""The checks before a render: what they find is the same on one core and on many, and every finding names its own time."""
import contextlib, io, os, tempfile, unittest

from motionkit import render

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAULTY = """
from motionkit import core as C, look, style
S = style.load({brand!r})
DUR = 12.0
def still(ctx, t):
    look.backdrop(ctx, 0)
    look.title(ctx, 'PAST THE EDGE', C.W - 100, 600, 170, 'primary')
def bare(ctx, t):
    if 6.0 <= t < 6.2:
        raise ValueError('broken here')
    ctx.set_source_rgb(1, 1, 1); ctx.rectangle(0, 0, C.W - 300 - 40 * t, C.H); ctx.fill()
    look.title(ctx, 'A \u2603' if t > 9 else 'A', 600, 600, 170, 'primary')
SHOTS = [(0.0, 5.0, still), (5.0, DUR, bare)]
"""


FLICKER = """
from motionkit import core as C, look, style
S = style.load({brand!r})
DUR = 4.0
def shot(ctx, t):
    ctx.set_source_rgb(1, 1, 1); ctx.rectangle(0, 0, C.W, C.H); ctx.fill()
    ctx.set_source_rgb(0, 0, 0); ctx.rectangle(200 + 60 * t, 700, 300, 200); ctx.fill()
    k = {k}
    ctx.rectangle(1200, 200, 400 * k, 300); ctx.fill()
SHOTS = [(0.0, DUR, shot)]
FORENSICS = {meant}
"""


class Drawn(unittest.TestCase):
    """forensics --draw: a film is read from its code, before any render"""

    def found(self, k, meant=(), **kw):
        from motionkit import forensics
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'film.py')
            with open(path, 'w') as f:
                f.write(FLICKER.format(brand=os.path.join(ROOT, 'examples', 'blank', 'brand.json'), k=k, meant=list(meant)))
            with contextlib.redirect_stdout(io.StringIO()):
                return forensics.check(None, render.load(path), **kw)

    def test_one_frame_change_is_found_at_its_time(self):
        found = self.found('1 if t >= 2.0 else 0')
        self.assertEqual({kind for _, kind, _ in found} - {'jump'}, {'pop'})
        self.assertTrue(all(abs(t - 2.0) < 0.05 for t, *_ in found), found)

    def test_the_same_thing_swelling_in_is_clean(self):
        self.assertEqual(self.found('max(0, C.swell(C.lin(t, 1.5, 2.0)))'), [])

    def test_a_meant_one_is_left_out_unless_all_are_asked_for(self):
        meant = [(1.9, 2.1, 'on purpose')]
        self.assertEqual(self.found('1 if t >= 2.0 else 0', meant), [])
        self.assertTrue(self.found('1 if t >= 2.0 else 0', meant, listed=True))


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.path = os.path.join(cls.dir.name, 'film.py')
        with open(cls.path, 'w') as f:
            f.write(FAULTY.format(brand=os.path.join(ROOT, 'examples', 'blank', 'brand.json')))
        cls.film = render.load(cls.path)
        cls.said = {}
        for jobs in (1, 3):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                render.run_checks(cls.path, cls.film, jobs=jobs)
            cls.said[jobs] = out.getvalue()

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def test_the_number_of_cores_changes_nothing(self):
        self.assertEqual(self.said[1], self.said[3])
        for lines in (render.check_motion(self.film), render.check_edges(self.film)):     # and in this process
            self.assertTrue(lines)
            self.assertIn('\n'.join(lines), self.said[3])

    def test_findings(self):
        for part in ('0.00s to 4.75s', '6.00s  the frame cannot be drawn: ValueError: broken here', 'bare canvas at the', "'PAST THE EDGE'"):
            self.assertIn(part, self.said[3])

    def test_a_missing_letter_is_named_where_it_shows(self):
        line = next(ln for ln in self.said[3].splitlines() if 'no glyph' in ln)
        self.assertAlmostEqual(float(line.split('s')[0]), 9.0, delta=0.1)


class Measuring(unittest.TestCase):
    def test_a_hand_is_not_traced_when_nobody_sees_it(self):
        from motionkit import core as C, craft, figure, hands, workdesk

        def holds(ctx, t):
            rig = figure.person(ctx, 900, 900, 700)
            workdesk.hold(ctx, rig, 'mug', 'R')
            C.log_box(ctx, 800, 300, 200, 80, 'a sign')
        craft._toy([(0, 1.0, holds)], 1.0)
        traced, trace = [], hands._Grid.trace
        hands._Grid.trace = lambda *a: traced.append(1) or trace(*a)
        try:
            boxes = render.measure(0.5)
            self.assertEqual(traced, [])
            render.frame(0.5, 0.1)
            self.assertTrue(traced)
        finally:
            hands._Grid.trace = trace
        self.assertIn('a sign', [b[4] for b in boxes])


if __name__ == '__main__':
    unittest.main()
