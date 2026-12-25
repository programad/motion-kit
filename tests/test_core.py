"""Drawing helpers, the brand, the camera, the storyboard and the small tools."""
import json, os, subprocess, sys, tempfile, types, unittest

import cairo
import numpy as np

from motionkit import (batch, camera, core as C, data, depth, expect, geo, look, lyrics, neon, storyboard, style, template, timing, transitions,
                       widgets)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def picture(w=400, h=300):
    """(context, a function that gives its pixels)"""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)

    def pixels():
        s.flush()
        return np.frombuffer(s.get_data(), np.uint8).reshape(h, w, 4).copy()
    return cairo.Context(s), pixels


class Text(unittest.TestCase):
    def test_spaced_letters_stay_in_their_box(self):
        ctx, _ = picture()
        for track in (0.0, 0.4):
            k = C.text_box(ctx, 'SPACED OUT', 0, 0, 300, 80, 60, (0, 0, 0, 1), track=track)
            self.assertLessEqual(C.text_w('SPACED OUT', k, 'text', track), 300)
            k = C.text_lines(ctx, 'some words that wrap over lines', 0, 0, 200, 200, 40, (0, 0, 0, 1), track=track)
            for line in C.wrap('some words that wrap over lines', 200 - 2 * C.PAD * k, k, 'text', track):
                self.assertLessEqual(C.text_w(line, k, 'text', track), 200)

    def test_a_lyric_row_of_only_a_dash(self):
        words = [timing.Word('"', 0, 0.2, 0), timing.Word('yes', 0.3, 0.6, 0)]
        self.assertEqual(len(lyrics.Block(words, (0, 0, 400, 200), rows=[1, 1]).places), 2)

    def test_a_line_keeps_its_commas_when_asked(self):
        W = [types.SimpleNamespace(text=q, t0=i, t1=i + 0.5) for i, q in enumerate(('Não,', 'desliga,'))]
        self.assertEqual(lyrics.Block(W, (0, 0, 900, 200)).texts, ['NÃO', 'DESLIGA'])
        b = lyrics.Block(W, (0, 0, 900, 200), commas=True, accent=('NÃO,', 'desliga'))
        self.assertEqual(b.texts, ['NÃO,', 'DESLIGA'])                # never after the last word
        self.assertEqual(b.accent, {'não', 'desliga'})


class HandDrawn(unittest.TestCase):
    def outline(self, x):
        """the points of a hand-drawn card that stands at x, measured from its own corner"""
        ctx, _ = picture(8, 8)
        C.rrect(ctx, x, 50, 300, 200, 20)
        C.wobble_path(ctx, 2.0)
        return np.array([pts[-2:] for _, pts in ctx.copy_path() if pts]) - (x, 50)

    def test_a_moving_shape_keeps_its_line(self):
        for x in range(0, 300, 10):
            was, now = self.outline(x), self.outline(x + 10)
            a, d = was[:-1], np.diff(was, axis=0)
            k = np.clip(((now[:, None] - a) * d).sum(2) / np.maximum((d ** 2).sum(1), 1e-9), 0, 1)
            gap = np.linalg.norm(now[:, None] - (a + k[..., None] * d), axis=2).min(axis=1)      # from each point to the old line
            self.assertLess(gap.max(), 0.4, x)


def columns(draw, w=700, h=200):
    """how much ink a drawing puts in each column of an empty picture"""
    ctx, pixels = picture(w, h)
    draw(ctx)
    return pixels()[..., 3].sum(axis=0).astype(float) / 255


class Numbers(unittest.TestCase):
    INK = (0, 0, 0, 1)

    def steady(self, draw, n=240, most=0.12):
        """no frame of draw(ctx, k), k from 0 to 1 in n steps, differs from the one before by more than a share of the ink"""
        was = None
        for i in range(n + 1):
            now = columns(lambda ctx: draw(ctx, i / n))
            if was is not None and max(was.sum(), now.sum()) > 0:
                self.assertLess(np.abs(np.cumsum(now - was)).max() / max(was.sum(), now.sum()), most, f'k = {i / n:.3f}')
            was = now

    def test_a_new_digit_does_not_jump(self):
        self.steady(lambda ctx, k: widgets.ticker(ctx, 1000, 350, 120, 80, k=k, prev=999, fill=self.INK))
        self.steady(lambda ctx, k: data.odometer(ctx, 998.5 + 2 * k, 350, 120, 80, self.INK, align='l', min_digits=4, tight=True))

    def test_a_number_with_signs_does_not_jump_when_it_loses_a_digit(self):
        self.steady(lambda ctx, k: widgets.rolling(ctx, 996, 1002, k, 350, 120, 80, fill=self.INK, prefix='$', suffix='%'))

    def test_a_comma_keeps_its_tail(self):
        style.load(os.path.join(ROOT, 'examples', 'one-user', 'brand.json'))       # a font whose comma hangs low
        def lowest(draw):
            ctx, pixels = picture(700, 300)
            draw(ctx)
            return np.nonzero(pixels()[..., 3].any(axis=1))[0].max()
        self.assertEqual(lowest(lambda ctx: widgets.ticker(ctx, 1000, 350, 200, 120, fill=self.INK)),
                         lowest(lambda ctx: C.text(ctx, ',', 350, 200, 120, self.INK, 'display')))

    def test_a_count_comes_to_rest_on_whole_digits(self):
        for sep in (',', '.'):
            draw = lambda v, fn: columns(lambda ctx: fn(ctx, v))
            got = draw(1280.8, lambda ctx, v: data.count(ctx, 0, v, 1.0, 350, 120, 80, self.INK, sep=sep))
            want = draw(1281, lambda ctx, v: data.odometer(ctx, v, 350, 120, 80, self.INK, sep=sep))
            self.assertTrue(np.array_equal(got, want))

    def test_every_bar_is_whole_at_the_end(self):
        a = columns(lambda ctx: widgets.bars(ctx, 0, 0, 700, 200, [5] * 12, k=1.0, colors=(self.INK,)))
        mid = [a[int(700 / (12 + 11 * 0.3) * (i * 1.3 + 0.5))] for i in range(12)]
        self.assertEqual(len(set(mid)), 1, mid)

    def test_money(self):
        self.assertEqual([widgets.money(v) for v in (1234.5, -5, -0.001)], ['$1,234.50', '-$5.00', '$0.00'])

    def test_the_stops_of_a_timeline(self):
        dots = lambda k: columns(lambda ctx: data.timeline(ctx, 100, 600, 60, ['o', 'o', 'o'], k, self.INK, self.INK))
        self.assertLess(dots(0.0)[100], 7)                                   # nothing but the faint line at the start
        end = dots(1.0)
        self.assertAlmostEqual(end[94:107].max(), end[594:607].max(), delta=0.5)


class Boxes(unittest.TestCase):
    """what a piece tells the checks about its place is where it is drawn"""
    def logged(self, draw):
        style.load(os.path.join(ROOT, 'examples', 'blank', 'brand.json'))
        rs = cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None)
        keep = C.RS, C.LOG, C.SPILL
        C.RS, C.LOG, C.SPILL = 1.0, [], []
        try:
            draw(cairo.Context(rs))
            boxes = [b for b in C.LOG if b[4] == 'it']
        finally:
            C.RS, C.LOG, C.SPILL = keep
        x, y, w, h = rs.ink_extents()
        return boxes[0][:4], (x, y, x + w, y + h)

    def test_a_bank_card(self):
        box, ink = self.logged(lambda c: widgets.credit_card(c, 900, 500, 400, tag='it'))
        self.assertLess(max(abs(a - b) for a, b in zip(box, ink)), 12, (box, ink))

    def test_a_mug_with_its_handle_on_either_side(self):
        for flip in (True, False):
            box, ink = self.logged(lambda c: widgets.mug(c, 900, 500, 120, flip=flip, tag='it'))
            self.assertLess(max(abs(box[i] - ink[i]) for i in (0, 2)), 12, (flip, box, ink))


class Gauge(unittest.TestCase):
    def test_the_lit_arc_follows_the_needle(self):
        style.load(os.path.join(ROOT, 'examples', 'blank', 'brand.json'))
        shots = []
        for v in (0.0, 0.5):
            ctx, pixels = picture(400, 400)
            widgets.speedometer(ctx, 200, 200, 180, v, needle='ink', glow=1.0)
            shots.append(pixels()[..., :3].astype(int))
        lit = np.abs(shots[1] - shots[0]).max(axis=2) > 60
        self.assertGreater(lit[:200].sum(), 500)                 # over the top, from the first tick to the middle one
        self.assertLess(lit[330:].sum(), 20)                     # and nothing under the hub


class Swell(unittest.TestCase):
    def test_a_big_thing_never_covers_a_third_of_its_way_in_a_frame(self):
        k = [C.swell(i / 15) for i in range(16)]                       # half a second
        self.assertLess(max(b - a for a, b in zip(k, k[1:])), 0.2)
        self.assertAlmostEqual(k[0], 0.0); self.assertAlmostEqual(k[-1], 1.0)
        self.assertTrue(1.0 < max(k) < 1.1)


class Lock(unittest.TestCase):
    def test_the_shackle_keeps_one_leg_in_the_body(self):
        style.load(os.path.join(ROOT, 'examples', 'blank', 'brand.json'))
        for open_ in (0.0, 0.25, 0.5, 0.75, 1.0):
            ctx, pixels = picture(400, 400)
            widgets.padlock(ctx, 200, 260, 100, open_=open_)
            row = pixels()[215, :, 3] > 128                      # just over the body, whose top is at 220
            self.assertTrue(row[160:180].any(), open_)
            self.assertEqual(row[220:240].any(), open_ < 0.4, open_)      # the other leg comes out


class Mountains(unittest.TestCase):
    def test_a_long_shot_has_no_jump(self):
        style.load(os.path.join(ROOT, 'examples', 'blank', 'brand.json'))

        def ridge(t):
            ctx, pixels = picture(480, 270)
            ctx.scale(0.25, 0.25)
            neon.mountains(ctx, 600, t, seed=2, wire=False)
            return pixels()[..., 3].astype(int)
        for t in (10.0, 66.65, 133.3):                           # the range used to jump back every 66.7 s
            moved = (np.abs(ridge(t + 1 / 30) - ridge(t)) > 100).mean()
            self.assertLess(moved, 0.01, t)


class Map(unittest.TestCase):
    def test_a_trail_grows_smoothly_to_its_end(self):
        pts = geo.route([(0, 100), (1800, 100)], 40)
        for dash in (None, (2, 1)):
            ends = []
            for i in range(0, 101):
                rs = cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None)
                geo.trail(cairo.Context(rs), pts, i / 100, (0, 0, 0, 1), 4, dash)
                x, _, w, _ = rs.ink_extents()
                ends.append(x + w)
            self.assertEqual(ends[0], 0)
            self.assertAlmostEqual(ends[-1], 1800, delta=4)
            if dash is None:
                self.assertLess(max(b - a for a, b in zip(ends[1:], ends[2:])), 40)


class Bubble(unittest.TestCase):
    def test_the_tail_is_one_shape_with_the_box(self):
        for tail, y in (('tl', 98), ('tr', 98), ('bl', 202), ('br', 202)):
            ctx, pixels = picture()
            look.bubble(ctx, 100, 100, 200, 100, (1, 1, 1, 0.5), tail)
            a = pixels()[..., 3]
            x = 100 + S.radius + 18 if tail[1] == 'l' else 300 - S.radius - 18
            column = a[min(y, 200 - 8):max(y, 100 + 8) + 1, int(x)]
            self.assertEqual(set(column.tolist()), {128}, tail)              # no gap and no double layer where they meet


S = style.CURRENT


class Brand(unittest.TestCase):
    def test_a_brand_does_not_keep_the_fonts_of_the_one_before(self):
        kit = C.FONTS['display']
        with tempfile.TemporaryDirectory() as d:
            for name, fonts in (('a', {'display': os.path.join(os.path.abspath(os.path.dirname(C.__file__)), '..', C.FONTS['mono'])}), ('b', {})):
                with open(os.path.join(d, name + '.json'), 'w') as f:
                    json.dump({'name': 'é ' + name, 'fonts': fonts}, f)
            style.load(os.path.join(d, 'a.json'))
            self.assertNotEqual(C.FONTS['display'], kit)
            style.load(os.path.join(d, 'b.json'))
            self.assertEqual(C.FONTS['display'], kit)


class Camera(unittest.TestCase):
    def test_a_cut_holds_the_view_before_it_whatever_the_order_of_the_keys(self):
        cam = camera.Camera().key(0, zoom=1.0).key(8, zoom=2.0)
        cam.cut(4, zoom=1.5)
        self.assertAlmostEqual(cam.view(3.99)[0], 1.0, places=2)
        self.assertAlmostEqual(cam.view(4.0)[0], 1.5, places=2)

    def test_a_move_that_ends_on_the_cut_is_still_made(self):
        cam = camera.Camera().key(0, zoom=1.0).key(4, zoom=2.0)
        cam.cut(4, zoom=1.0)
        self.assertGreater(cam.view(3.9)[0], 1.9)


class Expect(unittest.TestCase):
    def judge(self, e, shown):
        """judge one expectation on a thing that is on screen while shown(t)"""
        measure = lambda t: [(10, 10, 100, 100, 'car')] if shown(t) else []
        return e.judge(expect._Trace(measure, 10.0))

    def test_visible_means_still_there(self):
        self.assertIsNone(self.judge(expect.visible('car', by=3), lambda t: t > 1))
        self.assertIn('gone again', self.judge(expect.visible('car', by=3), lambda t: 1 < t < 2))
        self.assertIn('late', self.judge(expect.visible('car', by=3), lambda t: t > 4))

    def test_an_open_end_is_written_as_one(self):
        self.assertIn('the end', repr(expect.in_frame('car', 1.0)))


class Storyboard(unittest.TestCase):
    def test_every_transition_of_the_kit_is_a_seam(self):
        kinds = set(transitions.KINDS) - {'veil'} | {'mist', 'smoke', 'snow'}
        self.assertEqual(kinds - storyboard.SEAMS, set())

    def test_numbers(self):
        for text, n in (('3 boxes', 3), ('1,200 users', 1200), ('1,5 l', 1.5), ('12.5 %', 12.5), ('-4', -4), ('none', None)):
            self.assertEqual(storyboard._num(text), n, text)

    def test_a_text_with_a_loose_comma_is_named(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 's.csv')
            with open(p, 'w') as f:
                f.write('shot,start,end\n1,0,2\n2,2,4,oops\n')
            with self.assertRaisesRegex(SystemExit, 'shot 2 has more cells'):
                storyboard.load(p)
            with open(p, 'w') as f:
                f.write('shot,start,end\n1,0:02,2\n')
            with self.assertRaisesRegex(SystemExit, 'in seconds'):
                storyboard.load(p)


class Batch(unittest.TestCase):
    def test_file_names(self):
        self.assertEqual(batch.slug('João & Conceição'), 'joao-conceicao')
        self.assertEqual(batch.slug('Moss & Mallow'), 'moss-mallow')
        self.assertEqual(batch.slug('日本'), 'version')

    def test_no_row_of_that_name_is_an_error(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, 'template.json'), 'w') as f:
                json.dump({'file_name': 'name', 'fields': {'name': {'type': 'text', 'default': 'Sam'}}}, f)
            with open(os.path.join(d, 'rows.csv'), 'w') as f:
                f.write('name\nAnn\nBob\n')
            r = subprocess.run([sys.executable, '-m', 'motionkit.batch', os.path.join(d, 'film.py'), os.path.join(d, 'rows.csv'),
                                '--only', 'carl', '--check'], cwd=ROOT, capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('the rows are: ann, bob', r.stderr)


class Template(unittest.TestCase):
    def test_values(self):
        sp = {'fields': {'n': {'type': 'int', 'default': 5}, 'extra': {'type': 'int', 'optional': True},
                         'color': {'type': 'color', 'optional': True, 'brand': 'accent'}}}
        self.assertEqual(template.problems(sp, {'n': 1200.0}), [])
        self.assertEqual(template.fill(sp, {'n': 1200.0}), {'n': 1200, 'extra': None, 'color': ''})
        self.assertTrue(template.problems(sp, {'n': 1200.5}))

    def test_an_empty_colour_keeps_the_brand_one(self):
        style.load(os.path.join(ROOT, 'examples', 'blank', 'brand.json'))
        before = style.CURRENT.colors['accent']
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, 'template.json'), 'w') as f:
                json.dump({'fields': {'color': {'type': 'color', 'optional': True, 'brand': 'accent'}}}, f)
            template.apply_brand(template.fill(template.spec(d), {}), d)
        self.assertEqual(style.CURRENT.colors['accent'], before)


class Depth(unittest.TestCase):
    def test_a_layer_knows_its_own_enlargement(self):
        cam = camera.Camera()
        cam.key(0, 2.0, C.W / 2, C.H / 2)
        keep = C.CAMERA, C.RS, C.T, C.ZOOM
        C.CAMERA, C.RS, C.T, C.ZOOM = cam, 1.0, 1.0, 2.0
        try:
            ctx, _ = picture()
            with depth.layer(ctx, 0.5):
                far = C.ZOOM
            self.assertTrue(1.0 < far < 2.0, far)
            self.assertEqual(C.ZOOM, 2.0)
        finally:
            C.CAMERA, C.RS, C.T, C.ZOOM = keep


class Help(unittest.TestCase):
    def test_a_tool_without_options_says_what_it_does(self):
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, '-m', 'motionkit.timing', '--help'], cwd=d, capture_output=True, text=True,
                               env={**os.environ, 'PYTHONPATH': ROOT})
            self.assertEqual((r.returncode, os.listdir(d)), (0, []))
            self.assertGreater(len(r.stdout), 100)


if __name__ == '__main__':
    unittest.main()
