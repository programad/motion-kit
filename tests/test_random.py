"""Every random number of an item is drawn before the item can be skipped (docs/RULES.md, Motion).

A shared generator read after a `continue` gives the next items other numbers as soon as one item is skipped, so when
one spark dies all the later ones jump. `craft.late_draws` finds the pattern in code: `--check` runs it on a film, and this on
the kit and the scenes.
"""
import glob
import os
import unittest

from motionkit.craft import late_draws

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# what is skipped here never changes while the film runs (a book that does not fit the shelf), or the numbers belong
# to one item only. A film says the same with a comment on the line of the skip: `# the same every frame`
SAFE = {('motionkit/liquid.py', 'fizz'), ('motionkit/props.py', '_fridge_open'), ('motionkit/depth.py', 'skyline'),
        ('scenes/ai-mascot-room/scene.py', '_picture'), ('scenes/junction-above/scene.py', '_roof'),
        ('scenes/terminal/scene.py', '_bars'),
        ('scenes/meeting-room/scene.py', '_spaghetti')}         # lines appear in order: only undrawn ones change


class RandomBeforeSkip(unittest.TestCase):
    def test_the_pattern_is_found(self):
        bad = ("def f(ctx, t):\n r = rnd(1)\n for i in range(9):\n  a = r.random()\n  if a < t:\n   continue\n"
               "  b = r.random()\n")
        good = ("def f(ctx, t):\n r = rnd(1)\n for i in range(9):\n  a, b = r.random(), r.random()\n  if a < t:\n"
                "   continue\n  dot(b)\n")
        self.assertEqual(late_draws(bad), [('f', 7)])
        self.assertEqual(late_draws(good), [])

    def test_kit_and_scenes(self):
        found = []
        for path in sorted(glob.glob(HERE + '/motionkit/*.py') + glob.glob(HERE + '/scenes/*/scene.py')):
            name = os.path.relpath(path, HERE)
            with open(path, encoding='utf-8') as f:
                found += [f'{name}:{line} {fn}' for fn, line in late_draws(f.read()) if (name, fn) not in SAFE]
        self.assertEqual(found, [], 'draw every random number of an item before the line that may skip it')


if __name__ == '__main__':
    unittest.main()
