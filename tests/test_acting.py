"""Mascots told what to do by name (timeline.Repertoire), and soft shading (Canvas.soft, Art.soften, Art.form)."""
import unittest

import cairo
import numpy as np

from motionkit import rig, timeline as tl
from motionkit.drawn import Art, oval


class Repertoire(unittest.TestCase):
    REST = {'body': dict(rot=0.0), 'yaw': 0.0}
    WAVE = {'body': dict(rot=20.0, sy=1.1), 'keys': {'glad': 1.0}, 'yaw': 30.0}

    def test_an_action_starts_and_ends_at_rest_and_backs_away_first(self):
        c = tl.act_clip(self.REST, self.WAVE)
        self.assertEqual(c.value('body.rot', 0), 0.0)
        self.assertAlmostEqual(c.value('body.rot', c.frames), 0.0)
        self.assertLess(min(c.value('body.rot', f) for f in range(12)), -1.0)
        self.assertEqual(tl.Repertoire().action('wave', c).check(), [])

    def test_a_pop_or_an_action_that_never_comes_home_is_found(self):
        pop = tl.Clip(60, loop=False).key('body.rot', 0, 0.0).key('body.rot', 20, 0.0, 'hold').key('body.rot', 21, 30.0, 'hold')
        pop.key('body.rot', 59, 30.0).key('body.rot', 60, 0.0, 'hold')
        found = tl.Repertoire().action('bad', pop).check()
        self.assertTrue(any('jumps' in b for b in found), found)
        stuck = tl.Clip(30, loop=False).key('body.rot', 0, 0.0).key('body.rot', 20, 9.0)
        self.assertTrue(any('not at rest' in b for b in tl.Repertoire().action('stuck', stuck).check()))

    def test_a_state_is_on_only_between_its_times(self):
        loop = tl.Clip(60).swing('body.dy', (0.0, 10.0), 30)
        show = tl.Repertoire().state('dance', loop).cue(tl.Show(), 'dance', 2.0, until=4.0)
        self.assertEqual(show.at(1.0), {})
        self.assertGreater(abs(show.at(3.0 + 0.25)['body']['dy']), 1.0)
        self.assertAlmostEqual(show.at(5.0).get('body', {}).get('dy', 0.0), 0.0)


def _draw(art, w=300, h=300):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    c = cairo.Context(s)
    c.set_source_rgb(1, 1, 1)
    c.paint()
    art.draw(rig.CairoCanvas(c, {'a': (0.2, 0.4, 0.9, 1.0), 'b': (0.0, 0.0, 0.2, 1.0)}), {}, 150, 280)
    return np.frombuffer(s.get_data(), np.uint8).reshape(h, s.get_stride() // 4, 4)[:, :w, :3].astype(int)


class Soft(unittest.TestCase):
    def test_a_soft_shade_fades_where_a_sharp_one_steps(self):
        sharp, soft = Art(), Art()
        for a in (sharp, soft):
            a.part('root')
            a.add('root', oval(0, -130, 120, 120), 'a', name='body')
            a.add('root', oval(0, -130, 60, 60), 'b', clip='body', a=0.5)
        soft.soften({'b'}, 20.0)
        row = lambda img: img[150, 150:280, 0]
        levels = lambda img: len(set(row(img).tolist()))
        self.assertGreater(levels(_draw(soft)), levels(_draw(sharp)) + 4)

    def test_a_form_shades_inside_the_outline_only_and_more_underneath(self):
        plain, lit = Art(), Art()
        for a in (plain, lit):
            a.part('root')
            a.skin('a', 10)
            a.add('root', oval(0, -130, 120, 120), 'a', skin='only')
        lit.form('b', a=0.6, toward=(0.0, 1.0), depth=50, feather=40)
        p, q = _draw(plain), _draw(lit)
        self.assertTrue((p[:, :20] == q[:, :20]).all())                  # nothing outside the body
        self.assertLess(q[255, 150].sum(), p[255, 150].sum() - 30)       # darker underneath
        self.assertLess(abs(q[40, 150].sum() - p[40, 150].sum()), 10)    # the top untouched


if __name__ == '__main__':
    unittest.main()
