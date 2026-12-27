"""Regression cases for shared draws in frame-dependent branches."""
import textwrap
import unittest

from motionkit.craft import late_draws


def inspect_body(body):
    source = 'def sparks(ctx, t):\n    r = rnd(8)\n    for i in range(25):\n' + textwrap.indent(body, '        ')
    return late_draws(source)


class RandomBranches(unittest.TestCase):
    def test_conditional_value(self):
        for body in ('x = r.uniform(2, 5) if t > i else 0', 'draw(0 if hidden(t, i) else r.random())'):
            with self.subTest(body=body):
                self.assertEqual(inspect_body(body), [('sparks', 4)])

    def test_short_circuit(self):
        for expr in ('t and r.choice(colours)', 'visible or r.random()', 'i and t and r.gauss()'):
            with self.subTest(expr=expr):
                self.assertEqual(inspect_body('x = ' + expr), [('sparks', 4)])
        self.assertEqual(inspect_body('x = r.random() and visible(t)'), [])
        self.assertEqual(inspect_body('if t and r.random():\n    shine()'), [('sparks', 4)])

    def test_else_and_nested_skips(self):
        self.assertEqual(inspect_body('if t > i:\n    mark()\nelse:\n    continue\nx = r.random()'),
                         [('sparks', 8)])
        self.assertEqual(inspect_body('if i % 2:\n    if t > i:\n        break\nx = r.random()'),
                         [('sparks', 7)])

    def test_skip_applies_to_later_conditions(self):
        body = 'if t < i:\n    continue\nif i % 2:\n    mark(r.random(), r.random())'
        self.assertEqual(inspect_body(body), [('sparks', 7)])
        body = 'if t < i:\n    continue\nif r.random() < 0.2:\n    mark()'
        self.assertEqual(inspect_body(body), [('sparks', 6)])

    def test_constant_or_per_item_draws(self):
        self.assertEqual(inspect_body('if i % 2:\n    continue\nx = r.random()'), [])
        self.assertEqual(inspect_body('x = r.random() if i & 1 else 0'), [])
        self.assertEqual(inspect_body('x = visible and r.random()  # the same every frame'), [])
        self.assertEqual(inspect_body('r = rnd(i)\nx = t and r.random()'), [])
        self.assertEqual(inspect_body('x = r.uniform(1, 2) if t else r.uniform(3, 4)'), [])

    def test_balanced_ranges_inside_arithmetic(self):
        self.assertEqual(inspect_body('y = a - u*r.uniform(1, 2)*k if up else a + u*r.uniform(3, 4)*k'), [])
        body = 'y = (t and r.random()) if up else r.random()'
        self.assertEqual(inspect_body(body), [('sparks', 4)])
        body = 'if t < i:\n    continue\ny = 2*r.random() if up else 3*r.random()'
        self.assertEqual(inspect_body(body), [('sparks', 6)])
        self.assertEqual(inspect_body('x = r.randint(1, 2) if t else r.randint(3, 7)'), [('sparks', 4)])

    def test_shared_draw_can_hide_in_an_argument(self):
        body = 'x = r.uniform(1, r.random()) if t else r.uniform(3, 4)'
        self.assertEqual(inspect_body(body), [('sparks', 4)])
        self.assertEqual(inspect_body('x = r.uniform(1, 2) if t else s.uniform(3, 4)'), [('sparks', 4)])

    def test_loop_and_function_boundaries(self):
        inner = 'if t:\n    for k in items:\n        if k:\n            continue\nx = r.random()'
        self.assertEqual(inspect_body(inner), [])
        self.assertEqual(inspect_body('if t:\n    def later():\n        return r.random()'), [])
        nested = 'def outer(t):\n    def inner(*, t):\n        while running:\n            x = t and r.random()'
        self.assertEqual(late_draws(nested), [('inner', 4)])

    def test_early_draws_keep_their_place(self):
        good = 'v = r.random()\nif t < i:\n    continue\nspark(v if visible else 0)'
        self.assertEqual(inspect_body(good), [])
        self.assertEqual(inspect_body('if r.random() < t:\n    shine()'), [])
