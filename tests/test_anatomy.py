"""Limbs in space: a Plate turns with what it grows on, and a soft limb paints feathered shades."""
import math
import unittest

import numpy as np

from motionkit.anatomy import Tube, grown, spot, swing
from motionkit.drawn import oval
from motionkit.rig import RecordCanvas


class AnatomyTest(unittest.TestCase):
    def test_swing_turns_a_plate_with_its_tube(self):
        """an eye on a head turns with the head (it used to fail: a Plate has no points)"""
        eye = spot((0, 0, -100), 50, 0, 0, [(oval(0, 0, 10, 10), 'paper', 1.0, None)])
        head = Tube([(0, 0, -100)], 50, 'ink', kids=[eye])
        before = eye.root.copy()
        swing(head, np.array((0.0, 0.0, -100.0)), 90.0, 'y')
        self.assertAlmostEqual(float(np.linalg.norm(eye.root - (0, 0, -100))), float(np.linalg.norm(before - (0, 0, -100))), places=6)
        self.assertAlmostEqual(float(eye.root[0]), 0.0, places=6)          # it was ahead; a quarter turn puts it to the side
        self.assertAlmostEqual(abs(float(eye.root[1])), 50.0, places=6)
        self.assertAlmostEqual(abs(float(eye.across[0])), 1.0, places=6)   # and the way it faces turned too

    def test_soft_limb_paints_feathered_shades(self):
        """Tube(soft=) asks for a feathered fill of its shade; without it, no op is soft"""
        def body(soft):
            return lambda p: Tube([(0, 0, -60), (0, 0, -140)], (50, 55), 'ink', under=('muted', 0.3), gloss=('paper', 0.4), soft=soft)
        for soft, want in ((12.0, True), (None, False)):
            art = grown(body(soft))
            ops = art.items[-1]['fn'](dict(yaw=20.0), art.solve(dict(yaw=20.0)))
            self.assertEqual(any(isinstance(o[4], tuple) and o[4][0] == 'soft' for o in ops), want)
            art.draw(RecordCanvas({'ink': (0, 0, 0, 1), 'muted': (.5, .5, .5, 1), 'paper': (1, 1, 1, 1)}), dict(yaw=20.0), 0, 0, 1.0)


if __name__ == '__main__':
    unittest.main()
