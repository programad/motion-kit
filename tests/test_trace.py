"""Synthetic trace tests. No source pictures or film files are needed."""

from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

import cairo
import numpy as np

from motionkit import look, style, trace


def _edges(ring):
    for i, (x, y) in enumerate(ring):
        u, v = ring[i - 1]
        yield u, v, x, y


def _area(ring):
    return sum(x * v - y * u for x, y, u, v in _edges(ring)) / 2


def _winding(rings, x, y):
    # Independent ray from a cell centre towards +x in screen coordinates.
    count = 0
    for ring in rings:
        for u, a, v, b in _edges(ring):
            if u == v and u > x:
                count += int(a < y < b) - int(b < y < a)
    return count


def _words(surface):
    surface.flush()
    return np.ndarray((surface.get_height(), surface.get_width()), dtype='=u4',
                      buffer=surface.get_data(), strides=(surface.get_stride(), 4))


class GridTests(unittest.TestCase):
    def test_every_three_by_three_mask(self):
        for bits in range(512):
            mask = np.array([bool(bits & (1 << i)) for i in range(9)]).reshape(3, 3)
            edges, count = trace._edges(mask)
            rings = trace._rings(edges)
            self.assertEqual(sum(map(_area, rings)), mask.sum(), bits)
            perimeter = 0
            for ring in rings:
                self.assertEqual(len(set(ring)), len(ring), bits)
                self.assertEqual(ring[0], min(ring, key=lambda p: (p[1], p[0])))
                for x, y, u, v in _edges(ring):
                    self.assertNotEqual(x == u, y == v)
                    perimeter += abs(u - x) + abs(v - y)
            self.assertEqual(perimeter, count)
            for y, x in np.ndindex(mask.shape):
                self.assertEqual(_winding(rings, x + .5, y + .5), int(mask[y, x]), bits)

    def test_diagonal_islands_touching_hole_and_nested_island(self):
        for rows, areas in [
                (['10', '01'], [1, 1]),
                (['111', '101', '110'], [-1, 8]),
                (['11111', '10001', '10101', '10001', '11111'], [-9, 1, 25])]:
            mask = np.array([list(s) for s in rows]) == '1'
            rings = trace._rings(trace._edges(mask)[0])
            self.assertEqual(sorted(map(_area, rings)), areas)
        one = trace._layers(np.zeros((1, 1), int), 2)
        self.assertEqual(one, ((((0, 0), (1, 0), (1, 1), (0, 1)),), ()))
        self.assertEqual(trace._svg_path(one[0][0]), 'M0 0H1V1H0Z')

    def test_all_grey_boundaries_and_alpha_cut(self):
        grey = np.arange(256, dtype=float)[None, :]
        for n in (2, 3, 4, 7, 16):
            got = trace._quantise(10000 * grey, np.full_like(grey, 255), n, 0, 128)
            np.testing.assert_array_equal(got, (grey * n) // 256)
        # The semi-opaque cell contains premultiplied grey 64 at alpha 128.
        coverage = np.array([[0., 127., 128., 255.]])
        light = 10000 * np.array([[0., 127., 64., 255.]])
        got = trace._quantise(light, coverage, 4, 0, 128)
        np.testing.assert_array_equal(got, [[-1, -1, 2, 3]])

    def test_blur_does_not_expand_silhouette_or_admit_hidden_colour(self):
        light = 10000 * np.array([[0., 255., 0.]])
        coverage = np.full_like(light, 255.)
        np.testing.assert_array_equal(trace._quantise(light, coverage, 4, 1, 128), [[0, 1, 0]])
        coverage[0, 1] = 127
        light[0, 1] = 127 * 10000
        np.testing.assert_array_equal(trace._quantise(light, coverage, 4, 1, 128), [[0, -1, 0]])
        with self.assertRaisesRegex(ValueError, 'no visible'):
            trace._quantise(light, coverage * 0, 4, 1, 128)

    def test_native_rgb24_and_uneven_bins(self):
        rgb = cairo.ImageSurface(cairo.FORMAT_RGB24, 3, 1)
        _words(rgb)[:] = [[0x00ff0000, 0x0000ff00, 0x000000ff]]
        rgb.mark_dirty()
        light, coverage = trace._grid(rgb, 8)
        np.testing.assert_array_equal(trace._quantise(light, coverage, 16, 0, 128), [[3, 11, 1]])
        rgb = cairo.ImageSurface(cairo.FORMAT_RGB24, 5, 2)
        _words(rgb)[:] = [0, 0, 0xffffff, 0xffffff, 0]
        rgb.mark_dirty()
        light, coverage = trace._grid(rgb, 2)
        np.testing.assert_array_equal(trace._quantise(light, coverage, 4, 0, 128), [[0, 2]])

    def test_bound_complexity(self):
        with patch.object(trace, '_MAX_EDGES', 7):
            with self.assertRaisesRegex(ValueError, 'too many edges'):
                trace._layers(np.array([[0, 1]]), 2)


class FileTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.input = self.root / 'private-name.png'
        self.data = self.root / 'plates.json'
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 24, 24)
        words = _words(surface)
        words[:] = 0xff808080
        words[8:16, 8:16] = 0
        surface.mark_dirty()
        surface.write_to_png(str(self.input))
        self.addCleanup(style.use, style.CURRENT)
        style.use(style.Style(style.DEFAULTS))

    def cli(self, *args):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            trace.main([str(self.input), *(str(arg) for arg in args)])

    def test_round_trip_and_svg(self):
        p = trace.trace_png(self.input, tones=3, blur=0, source='asset-07')
        self.assertEqual(p.sha256, hashlib.sha256(self.input.read_bytes()).hexdigest())
        self.assertEqual(p.source, 'asset-07')
        self.assertNotIn(self.input.stem, p.json())
        self.data.write_text(p.json(), encoding='utf-8')
        self.assertEqual(trace.load(self.data), p)
        self.assertEqual(trace.load(self.data).json(), p.json())
        self.assertEqual(trace.trace_png(self.input, tones=3, blur=0, source='asset-07').svg(), p.svg())
        dom = ElementTree.fromstring(p.svg(screen=1))
        paths = dom.findall('{*}path')
        self.assertEqual(len(paths), 1)
        self.assertEqual(paths[0].get('id'), 'tone-1')
        self.assertEqual(paths[0].get('fill'), 'url(#dots)')
        self.assertEqual(paths[0].get('d'), 'M0 0H24V24H0ZM8 8V16H16V8Z')
        self.assertEqual(dom.get('fill-rule'), 'nonzero')
        with self.assertRaises(ValueError):
            p.svg(screen=0)

    def test_clipped_dots_and_draw_state(self):
        p = trace.trace_png(self.input, tones=3, blur=0)
        dst = cairo.ImageSurface(cairo.FORMAT_ARGB32, 24, 24)
        ctx = cairo.Context(dst)
        ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        ctx.rectangle(1, 2, 3, 4)
        original = list(ctx.copy_path())
        with patch.object(look, 'block', wraps=look.block) as block:
            p.draw(ctx, ('ink', 'primary', 'paper'), screen=1, cell=8)
            self.assertEqual(block.call_count, 1)
            self.assertEqual(block.call_args.args[2], 'paper')
        pixels = _words(dst)
        self.assertEqual(int(pixels[12, 12]), 0)  # hole includes a dot centre
        self.assertNotEqual(pixels[4, 4], pixels[0, 0])
        self.assertEqual(int(pixels[4, 4]) >> 24, 255)
        self.assertEqual(list(ctx.copy_path()), original)
        self.assertEqual(ctx.get_fill_rule(), cairo.FILL_RULE_EVEN_ODD)
        with self.assertRaises(KeyError):
            p.draw(ctx, ('ink', 'unavailable', 'paper'))
        with self.assertRaises(ValueError):
            p.draw(ctx, ('ink', 'paper'))

    def test_cli_default_and_private_proof(self):
        with patch.object(trace, '_write') as write:
            self.cli('--tones', 4)
            self.assertEqual(write.call_args.args[0][0][0], Path('out/private-name.plates.json'))
        brand = self.root / 'brand.json'
        brand.write_text('{}', encoding='utf-8')
        proof = self.root / 'proof.png'
        svg = self.root / 'tone.svg'
        previous = style.CURRENT
        self.cli('--out', self.data, '--svg', svg, '--proof', proof, '--brand', brand,
                 '--inks', 'ink,primary,paper', '--tones', 3, '--screen', 1)
        self.assertIs(style.CURRENT, previous)
        p = trace.load(self.data)
        self.assertEqual(svg.read_text(encoding='utf-8'), p.svg(screen=1))
        sheet = cairo.ImageSurface.create_from_png(str(proof))
        self.assertEqual((sheet.get_width(), sheet.get_height()), (656, 328))

    def test_moving_flat_plates_leave_no_transparent_crack(self):
        labels = np.array([[0, 1, 2]] * 4, dtype=np.int8)
        p = trace.Plates(3, 4, trace._layers(labels, 3), '0' * 64, None, 0., 128, 4)
        for screen in (None, 1):
            for offset in (0.25, 0.5, 0.75):
                with self.subTest(screen=screen, offset=offset):
                    dst = cairo.ImageSurface(cairo.FORMAT_ARGB32, 40, 48)
                    ctx = cairo.Context(dst)
                    ctx.translate(1 + offset, 2)
                    ctx.scale(10, 10)
                    p.draw(ctx, ('ink', 'primary', 'paper'), screen=screen, cell=2)
                    alpha = _words(dst) >> 24
                    self.assertGreaterEqual(int(alpha[3:41, 2:31].min()), 254)
                    self.assertEqual(int(alpha[:, 32:].max()), 0)
                    self.assertEqual(ctx.get_operator(), cairo.OPERATOR_OVER)

    def test_flat_plates_preserve_a_preexisting_clip(self):
        p = trace.trace_png(self.input, tones=3, blur=0)
        dst = cairo.ImageSurface(cairo.FORMAT_ARGB32, 24, 24)
        ctx = cairo.Context(dst)
        ctx.rectangle(0, 0, 10.5, 24)
        ctx.clip()
        p.draw(ctx, ('ink', 'primary', 'paper'))
        alpha = _words(dst) >> 24
        self.assertTrue(126 <= int(alpha[2, 10]) <= 129)
        self.assertFalse(alpha[:, 11:].any())
        self.assertFalse(alpha[8:16, 8:16].any())

    def test_reject_collisions_before_any_output(self):
        original = self.input.read_bytes()
        for path in (self.input, self.data):
            with self.assertRaises(SystemExit):
                self.cli('--out', self.data, '--svg', path)
            self.assertFalse(self.data.exists())
        self.assertEqual(self.input.read_bytes(), original)
        self.data.write_bytes(b'keep')
        with self.assertRaises(SystemExit):
            self.cli('--out', self.data)
        self.assertEqual(self.data.read_bytes(), b'keep')

    def test_reject_malformed_data_and_options(self):
        for args in (dict(alpha=0), dict(tones=1), dict(tones=17), dict(size=0), dict(size=1025),
                     dict(blur=-1), dict(blur=float('nan')), dict(source='../private')):
            with self.assertRaises(ValueError):
                trace.trace_png(self.input, **args)
        p = trace.trace_png(self.input, tones=3, blur=0)
        data = json.loads(p.json())
        data['layers'][1][0][0][0] = 25
        self.data.write_text(json.dumps(data), encoding='utf-8')
        with self.assertRaises(ValueError):
            trace.load(self.data)
        header = self.input.read_bytes()[:16]
        for bad in (b'wrong type', header + struct.pack('>II', 100000, 100000) + bytes(9)):
            self.input.write_bytes(bad)
            with self.assertRaises(ValueError):
                trace.trace_png(self.input)


if __name__ == '__main__':
    unittest.main()
