"""Places: how things come and go with the dial, and the checks that watch it."""
import colorsys, glob, os, re, types, unittest

from motionkit import amb, buildings, core as C, extras, props, scenes, steady, style, vehicles, vfx

style.load(os.path.join(scenes.ROOT, 'examples', 'blank', 'brand.json'))


def place(front):
    """a scene of one drawing"""
    return types.SimpleNamespace(back=lambda ctx, t, d: C.rect(ctx, 0, 0, C.W, C.H, (0.2, 0.2, 0.25, 1)), front=front)


def box(ctx, a=1.0, x=600):
    C.rect(ctx, x, 300, 400, 400, (0.95, 0.8, 0.3, a))


def inked(draw):
    """how much of every pixel a drawing covers or changes (0..255), over a flat ground"""
    ground = lambda ctx: C.rect(ctx, 0, 0, C.W, C.H, (0.0, 0.0, 0.5, 1))
    a = steady.picture(lambda ctx, t: (ground(ctx), draw(ctx, t)), 1.0, 1.0).astype(int)
    return abs(a - steady.picture(lambda ctx, t: ground(ctx), 1.0, 1.0).astype(int)).max(axis=2)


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

    def test_the_check_finds_a_row_timed_by_hand(self):
        self.assertEqual(scenes.by_hand('k = C.clamp(d * 3 - i)\nk = come(d, (i + 0.5) / 4)\nk = C.clamp((d - 0.4) / 0.5)'), [1])


class Sky(unittest.TestCase):
    def test_a_deep_sky_keeps_the_hue_of_the_sky_in_every_look(self):
        """a teal sky mixed with a coral main colour is grey"""
        was = style.CURRENT
        try:
            for brand in glob.glob(os.path.join(scenes.ROOT, 'styles', '*', 'brand.json')):
                style.load(brand)
                h0, l0, s0 = colorsys.rgb_to_hls(*scenes.tone('sky')[:3])
                h, l1, s1 = colorsys.rgb_to_hls(*scenes.deep_sky(0.3)[:3])
                self.assertLess(l1, l0 + 1e-6, brand)
                if s0 > 0.15:
                    self.assertLess(abs((h - h0 + 0.5) % 1 - 0.5), 0.1, brand)
                    self.assertGreater(s1, s0 * 0.6, brand)
        finally:
            style.CURRENT = was

    def test_the_evening_never_turns_grey(self):
        """day straight to dusk is blue plus orange: grey. The horizon stays a colour all the way in a colourful look"""
        was = style.CURRENT
        try:
            for name in ('flat-vector', 'vintage-print', 'paper-cutout'):
                style.load(os.path.join(scenes.ROOT, 'styles', name, 'brand.json'))
                for i in range(12, 34):                               # from the first gold to the end of dusk
                    low = scenes.hour(i / 40)[1][:3]
                    self.assertGreater(max(low) - min(low), 0.25, (name, i / 40))
        finally:
            style.CURRENT = was

    def test_walls_sink_into_the_night_and_lit_windows_do_not(self):
        at = {}
        for lit in (0.0, 1.0):
            box = {}
            pic = steady.picture(lambda ctx, t: (C.rect(ctx, 0, 0, C.W, C.H, (0, 0, 0, 1)), box.update(buildings.house(ctx, 900, 900, 900, lit=lit, t=t, shadow=False))), 1.0, 1.0)
            wx, wy, ww, wh = box['windows'][0]
            at[lit] = (pic[880 - 60, 900 - 440].mean(), pic[int(wy + wh * 0.25), int(wx + ww * 0.25)].mean())
        self.assertLess(at[1.0][0], 0.75 * at[0.0][0])                # the wall
        self.assertGreater(at[1.0][1], at[1.0][0] + 25)               # the window glows against it
        self.assertLess(at[0.0][1], at[0.0][0])                       # by day the glass is the darker

    def test_a_moon_fades_in_as_one_shape(self):
        pic = inked(lambda ctx, t: amb.crescent(ctx, 900, 500, 200, (1, 1, 1, 0.5)))
        self.assertLess(pic[500, 760], 2)                             # nothing where the shadow side is
        self.assertGreater(pic[480, 1060], 60)

    def test_a_cloud_stands_on_a_flat_base(self):
        for seed in range(1, 9):
            pic = inked(lambda ctx, t: amb.cloud(ctx, 900, 500, 400, (1, 1, 1, 1), seed, t))
            rows = pic.max(axis=1).nonzero()[0]
            self.assertLessEqual(rows[-1], 601)
            self.assertGreater((pic[597] > 60).sum(), 330, seed)     # the base is one line, not the feet of five balls


class Standing(unittest.TestCase):
    def test_the_wheels_are_the_lowest_thing_on_a_plane(self):
        got = {}
        pic = inked(lambda ctx, t: got.update(vehicles.plane(ctx, 960, 400, 1500, gear=1.0, t=t, shadow=False)))
        low = pic.max(axis=1).nonzero()[0][-1]
        self.assertLess(abs(low - got['ground']), 4)
        near = (pic[int(low) - 6] > 60).nonzero()[0]                # only tyres down there: a few short runs
        self.assertLess(len(near), 0.08 * 1500)

    def test_someone_getting_up_keeps_the_feet_on_the_floor(self):
        for view in ('front', 'back', 'side'):
            low = [inked(lambda ctx, t: extras.stander(ctx, 900, 900, 700, (0.8, 0.2, 0.2, 1), t, 2, view=view, shadow=False, down=q))
                   .max(axis=1).nonzero()[0] for q in (0.0, 0.2)]
            self.assertLess(abs(int(low[0][-1]) - int(low[1][-1])), 4, view)
            self.assertGreater(low[1][0], low[0][0] + 80, view)       # and the head is lower


class Counts(unittest.TestCase):
    def test_rain_and_dust_take_a_fraction_of_a_drop(self):
        """a count that follows a dial brings its last drop in by degrees"""
        for fn in (vfx.rain, vfx.snow, vfx.streaks, amb.specks, amb.bokeh):
            a, b, c = (sum(float(steady.picture(lambda ctx, t: fn(ctx, t, n=n), 2.0 + i, 0.25).sum()) for i in range(6)) for n in (6, 6.5, 7))
            self.assertGreater(c, a, fn.__name__)
            self.assertLess(abs(b - (a + c) / 2), 0.2 * (c - a), fn.__name__)


class Desk(unittest.TestCase):
    def test_the_late_night_desk_hides_the_legs_of_whoever_is_behind_it(self):
        sc = scenes.load('late-night-desk')
        A = sc.layout()
        x0, x1 = A['_']['desk_x']
        low = int(A['desk_y'] + A['top'])
        leg = lambda ctx: C.rect(ctx, (x0 + x1) / 2 - 200, 300, 400, C.H - 300, (1, 0, 0, 1))
        bare = steady.picture(lambda ctx, t: scenes.draw(ctx, t, sc, 0.5), 1.0, 1.0).astype(int)
        with_ = steady.picture(lambda ctx, t: scenes.draw(ctx, t, sc, 0.5, leg), 1.0, 1.0).astype(int)
        k = bare.shape[0] / C.H
        diff = abs(with_ - bare).max(axis=2)
        self.assertGreater(diff[:int(A['desk_y'] * k) - 4].max(), 60)          # there is somebody behind it
        self.assertLess(diff[int(low * k) + 4:].max(), 12)                     # and nothing of them under it

    def test_the_typist_has_both_hands_on_the_keyboard(self):
        sc = scenes.load('late-night-desk')
        A = sc.layout()
        left = A['seat'][0] + A['person_h'] * sc.KEYS
        got = []
        for who in ('pop-iris', 'pop-sam', 'pop-max', 'pop-bruno', 'pop-nana'):
            steady.picture(lambda ctx, t: got.append((who, sc.typist(ctx, t, 0.5, who))), 1.0, 1.0)
        for who, rig in got:
            for nm in 'RL':
                x, y = rig.screen('hand' + nm)
                self.assertTrue(left - 30 < x < left + A['person_h'] * 0.55 + 30, (who, nm, x))
                self.assertTrue(A['desk_y'] < y < A['desk_y'] + A['top'], (who, nm, y))


class Bed(unittest.TestCase):
    def test_the_duvet_lies_over_whoever_sleeps_under_it(self):
        x, y, w = 960, 860, 960
        d0 = x - w * 0.26                                             # the duvet's near end, the head on the left
        for high in (y - w * 0.27, y - w * 0.34):
            def belly(ctx):
                def lying(pillow, my):
                    C.rect(ctx, d0 + w * 0.05, high, w * 0.2, my - high, (0, 1, 0, 1))
                    return high
                props.bed(ctx, x, y, w, sleeper=1.0, lying=lying)
            seen = steady.picture(lambda ctx, t: belly(ctx), 1.0, 1.0).astype(int)
            green = (seen[..., 1] > 200) & (seen[..., 0] < 60) & (seen[..., 2] < 60)
            self.assertLess(green.sum(), w * 0.2 * 2, high)

    def test_someone_of_the_cast_sleeps_in_the_bedroom(self):
        sc = scenes.load('on-call-bedroom')
        a, b = (steady.picture(lambda ctx, t: sc.back(ctx, t, 1.0, **o), 1.0, 1.0).astype(int) for o in ({}, {'head': False}))
        px, py = sc.layout()['pillow']
        face = a[int(py) - 90:int(py) + 10, int(px) - 60:int(px) + 60]
        self.assertGreater(abs(a - b).max(), 60)
        self.assertGreater(len({tuple(c // 24) for c in face.reshape(-1, face.shape[2])}), 6)      # hair, skin, eye, shirt: no plain ball

    def test_a_room_makes_way_for_lettering(self):
        for name, o, at in (('living-room', {'pics': ()}, lambda A: [q[:2] for q in A['_']['pics']]),
                            ('on-call-bedroom', {'clock': (-500, -500), 'head': False}, lambda A: [A['clock']])):
            sc = scenes.load(name)
            a, b = (steady.picture(lambda ctx, t: sc.back(ctx, t, 0.0, **k), 1.0, 1.0).astype(int) for k in ({'head': False}, o))
            for x, y in at(sc.layout()):
                self.assertGreater(abs(a - b)[int(y) - 40:int(y) + 40, int(x) - 40:int(x) + 40].max(), 40, name)


class Films(unittest.TestCase):
    def test_a_face_or_a_pose_in_the_example_reels_never_changes_in_one_frame(self):
        flip = re.compile(r"(expr|pose)='[\w-]+' if [^,]*\b(dial|lt|t) [<>]")
        for f in sorted(glob.glob(os.path.join(scenes.ROOT, 'examples', '*', 'film.py'))):
            with open(f, encoding='utf-8') as fh:
                for i, line in enumerate(fh):
                    self.assertIsNone(flip.search(line), f'{f}:{i + 1}: ease it with figure.expr_at or figure.act_at')


if __name__ == '__main__':
    unittest.main()
