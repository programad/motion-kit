"""Every random number of an item is drawn before the item can be skipped (docs/RULES.md, Motion).

A shared generator read after a `continue` gives the next items other numbers as soon as one item is skipped, so when
one spark dies all the later ones jump. This reads the code of the kit and the scenes and finds that pattern.
"""
import ast
import glob
import os
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DRAWS = {'uniform', 'random', 'choice', 'gauss', 'randint', 'randrange', 'triangular', 'normal', 'sample'}
CLOCK = {'t', 'k', 'lt', 'tt', 'p'}                 # a function that takes one of these is drawn again every frame

# what is skipped here never changes while the film runs (a book that does not fit the shelf), or the numbers belong
# to one item only
SAFE = {('motionkit/liquid.py', 'fizz'), ('motionkit/props.py', '_fridge_open'), ('motionkit/depth.py', 'skyline'),
        ('scenes/ai-mascot-room/scene.py', '_picture'), ('scenes/junction-above/scene.py', '_roof'),
        ('scenes/terminal/scene.py', '_bars'),
        ('scenes/meeting-room/scene.py', '_spaghetti')}         # lines appear in order: only undrawn ones change


def _draws(node):
    return [n for n in ast.walk(node) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
            and n.func.attr in DRAWS and isinstance(n.func.value, ast.Name)]


def late_draws(source):
    """[(function, line)] where a generator made outside the loop is read after an item may have been skipped"""
    out = []
    for fn in ast.walk(ast.parse(source)):
        if not isinstance(fn, ast.FunctionDef) or not CLOCK & {a.arg for a in fn.args.args}:
            continue
        for loop in ast.walk(fn):
            if not isinstance(loop, (ast.For, ast.While)):
                continue
            own = {x.id for s in ast.walk(loop) if isinstance(s, ast.Assign) for x in s.targets if isinstance(x, ast.Name)}
            index = {n.id for n in ast.walk(loop.target) if isinstance(n, ast.Name)} if isinstance(loop, ast.For) else set()
            skipped = False
            for st in loop.body:
                late = [c for c in _draws(st) if c.func.value.id not in own]
                if isinstance(st, ast.If):
                    names = {n.id for n in ast.walk(st.test) if isinstance(n, ast.Name)}
                    inside = [c for b in st.body + st.orelse for c in _draws(b) if c.func.value.id not in own]
                    if inside and not names <= index:       # `if i < 6` is the same every frame
                        out.append((fn.name, inside[0].lineno))
                    if any(isinstance(b, (ast.Continue, ast.Break)) for b in st.body) and not names <= index:
                        skipped = True
                elif late and skipped:
                    out.append((fn.name, late[0].lineno))
                    break
    return out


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
