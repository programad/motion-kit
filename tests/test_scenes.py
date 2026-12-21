"""Places: how things come and go with the dial, and the checks that watch it."""
import os, types, unittest

from motionkit import amb, core as C, scenes, steady, style, vfx

style.load(os.path.join(scenes.ROOT, 'examples', 'blank', 'brand.json'))


def place(front):
    """a scene of one drawing"""
    return types.SimpleNamespace(back=lambda ctx, t, d: C.rect(ctx, 0, 0, C.W, C.H, (0.2, 0.2, 0.25, 1)), front=front)


def box(ctx, a=1.0, x=600):
    C.rect(ctx, x, 300, 400, 400, (0.95, 0.8, 0.3, a))


class Dial(unittest.TestCase):
    def test_come_is_never_half_way_where_films_hold_the_dial(self):
        for at in [i / 50 for i in range(1, 50)]:
            for d in scenes.HOLDS:
                self.assertIn(round(scenes.come(d, at), 3), (0.0, 1.0), (at, d))
            self.assertEqual((scenes.come(0.0, at), scenes.come(1.0, at)), (0.0, 1.0))

    def test_pieces_start_empty_end_whole_and_wait_at_the_holds(self):
        for n in range(1, 13):
            self.assertEqual(scenes.pieces(n, 0.0), [])
            self.assertEqual([round(q, 3) for _, q in scenes.pieces(n, 1.0)], [1.0] * n)
            for d in scenes.HOLDS:
                for k in (d, C.smooth(d)):
                    self.assertTrue(all(q > 0.99 for _, q in scenes.pieces(n, k)), (n, k))

    def test_the_check_finds_a_pop_and_lets_an_eased_one_through(self):
        self.assertTrue(scenes.pops(place(lambda ctx, t, d: box(ctx) if d > 0.4 else None)))
        self.assertFalse(scenes.pops(place(lambda ctx, t, d: box(ctx, scenes.come(d, 0.4)))))

    def test_the_check_finds_a_clock_the_dial_scales(self):
        self.assertTrue(scenes.scaled_clock(place(lambda ctx, t, d: box(ctx, x=600 + 400 * C.math.sin(t * (1 + d))))))
        self.assertFalse(scenes.scaled_clock(place(lambda ctx, t, d: box(ctx, x=600 + 400 * C.mix(C.math.sin(t), C.math.sin(2 * t), d)))))


class Counts(unittest.TestCase):
    def test_rain_and_dust_take_a_fraction_of_a_drop(self):
        """a count that follows a dial brings its last drop in by degrees"""
        for fn in (vfx.rain, vfx.snow, vfx.streaks, amb.specks, amb.bokeh):
            a, b, c = (sum(float(steady.picture(lambda ctx, t: fn(ctx, t, n=n), 2.0 + i, 0.25).sum()) for i in range(6)) for n in (6, 6.5, 7))
            self.assertGreater(c, a, fn.__name__)
            self.assertLess(abs(b - (a + c) / 2), 0.2 * (c - a), fn.__name__)


if __name__ == '__main__':
    unittest.main()
