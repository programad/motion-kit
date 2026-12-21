"""A person drawn in a style: one garment, one ink; the far arm is skin, the shoes are not; nobody goes missing."""
import os
import sys
import unittest

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from motionkit import core as C, figure, look, steady, style, styled                            # noqa: E402


def load(slug):
    style.load(os.path.join(HERE, 'styles', slug, 'brand.json'))


def inked(draw, rs=0.5):
    """the materials of a character and the ink each got: [(rgb 0-255, ink rgba, skin?)]"""
    seen = []
    keep = styled.inks

    def spy(cols, *a, **k):
        out = keep(cols, *a, **k)
        seen[:] = [(tuple(int(v * 255 + 0.5) for v in c[:3]), o[1], o[2]) for c, o in zip(cols, out)]
        return out
    styled.inks = spy
    try:
        steady.picture(lambda c, t: look.character(c, draw, at=(450, 860)), 2.0, rs)
    finally:
        styled.inks = keep
    return seen


def near(seen, rgb):
    """the entry whose own colour is nearest to rgb"""
    return min(seen, key=lambda e: sum(abs(a - b) for a, b in zip(e[0], rgb)))


class Garments(unittest.TestCase):
    def test_two_legs_of_one_pair_of_trousers_go_toward_one_ink(self):
        load('paper-cutout')
        seen = inked(lambda c: figure.person(c, 450, 860, 800, 'pop-zola', 'arms-crossed', yaw=60, t=2.0))
        lit, shade = near(seen, (232, 180, 74)), near(seen, (212, 162, 68))
        self.assertIsNot(lit, shade, 'the drawing has no far leg any more: pick another person')
        a, b = (styled.oklab(np.array(e[1][:3], np.float32)) for e in (lit, shade))
        turn = abs(np.degrees(np.arctan2(a[2], a[1]) - np.arctan2(b[2], b[1])))
        self.assertLess(turn, 8, f'the far leg is another colour: {lit[1]} and {shade[1]}')


class Hair(unittest.TestCase):
    def test_long_hair_is_one_ink_from_every_side_and_not_the_trousers(self):
        for slug in ('woodblock', 'paper-cutout'):
            load(slug)
            got = []
            for yaw in (0, 60, 120):
                seen = inked(lambda c: figure.person(c, 450, 860, 800, 'pop-iris', 'stand', yaw=yaw, t=1.0), 1)
                cap, lengths = near(seen, (142, 59, 46)), near(seen, (108, 51, 47))
                red = near(seen, (226, 73, 59))
                got.append(cap[1])
                with self.subTest(slug=slug, yaw=yaw):
                    hue = [np.degrees(np.arctan2(*styled.oklab(np.array(e[1][:3], np.float32))[[2, 1]])) for e in (cap, lengths, red)]
                    self.assertLess(abs(hue[0] - hue[1]), 12, 'a cap of one colour over lengths of another')
                    self.assertGreater(abs(hue[0] - hue[2]), 8, 'the hair is printed in the ink of the trousers')
            self.assertLess(max(np.abs(np.array(g) - np.array(got[0])).max() for g in got), 0.02, f'{slug}: the hair changes ink as they turn')

    def test_a_pair_of_shoes_is_one_colour(self):
        load('paper-cutout')
        seen = inked(lambda c: figure.person(c, 450, 860, 800, 'pop-nana', 'stand', yaw=60, t=1.0), 1)
        a, b = (styled.oklab(np.array(near(seen, rgb)[1][:3], np.float32)) for rgb in ((232, 180, 74), (211, 161, 67)))
        self.assertLess(abs(np.degrees(np.arctan2(a[2], a[1]) - np.arctan2(b[2], b[1]))), 8)


class Skin(unittest.TestCase):
    def setUp(self):
        load('chalkboard')

    def test_the_far_arm_is_skin_and_the_shoes_are_not_at_every_size(self):
        for pose, yaw in (('sit-cross', 60), ('stand', 30)):
            for rs in (0.5, 0.75, 1):
                seen = inked(lambda c: figure.person(c, 450, 800, 700, 'pop-bruno', pose, yaw=yaw, t=1.0), rs)
                with self.subTest(pose=pose, rs=rs):
                    self.assertTrue(near(seen, (201, 139, 98))[2], 'the face is not skin')
                    self.assertTrue(near(seen, (180, 122, 88))[2], 'the far arm is not skin')
                    self.assertFalse(near(seen, (136, 88, 59))[2], 'the brown shoes are drawn as bare feet')


class Everyone(unittest.TestCase):
    def test_a_person_sitting_on_the_floor_is_drawn(self):
        load('chalkboard')

        def pic(c, t):
            look.character(c, lambda q: figure.person(q, 450, 800, 700, 'pop-bruno', 'sit-cross', yaw=60, t=1.0), at=(450, 860))
        empty = steady.picture(lambda c, t: None, 1.0, 0.5)
        got = steady.picture(pic, 1.0, 0.5)
        self.assertGreater(int((np.abs(got.astype(int) - empty.astype(int)).max(-1) > 20).sum()), 10000)

    def test_a_thing_of_a_few_pixels_takes_the_manner_too(self):
        load('linocut')
        for w, h in ((1, 1), (2, 3), (0.6, 40)):
            got = steady.picture(lambda c, t: look.character(c, lambda q: C.rect(q, 500, 500, w, h, (1, 0, 0)), at=(500, 500)), 1.0, 1.0)
            self.assertEqual(got.shape[2], 3)                          # it used to stop the film: no colour was common enough


if __name__ == '__main__':
    unittest.main()
