"""Trace a film's own PNG into disjoint tone plates. See docs/TRACE.md for rights and review.

    python -m motionkit.trace in.png --tones 4

Trace once. Load the JSON once per film, then draw it in the shot's local frame.
"""

import argparse
import hashlib
import io
import json
import math
import os
from dataclasses import dataclass
from pathlib import Path
import re
import struct
import sys

import cairo
import numpy as np

from . import core as C
from . import look, style


_FORMAT = 'motionkit.plates/1'
_MAX_BYTES = 32 * 1024 * 1024
_MAX_EDGES = 200_000
_RIGHTS = ('Only trace a picture the film has rights to use. Never trace another brand '
           'or character. Keep sources, plates and review sheets private.')


def _integer(value, low, high):
    return type(value) is int and low <= value <= high


def _options(tones, blur, alpha, size, source):
    if not _integer(tones, 2, 16):
        raise ValueError('tones must be an integer from 2 to 16')
    if type(blur) not in (int, float) or not (blur == 0 or 0.1 <= blur <= 12):
        raise ValueError('blur must be 0 or a Gaussian sigma from 0.1 to 12')
    if not _integer(alpha, 1, 255):
        raise ValueError('alpha must be an integer from 1 to 255')
    if not _integer(size, 1, 1024):
        raise ValueError('size must be an integer from 1 to 1024')
    if source is not None and (not isinstance(source, str) or not re.fullmatch(
            r'[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}', source)):
        raise ValueError('source must be a short rights reference, e.g. asset-07')


def _screen(tones, screen, cell):
    if screen is not None and not _integer(screen, 1, tones - 2):
        raise ValueError('screen must be a middle tone index, counting from 0 at the darkest')
    if not _integer(cell, 2, 128):
        raise ValueError('cell must be an integer from 2 to 128')


def _read_png(path):
    with Path(path).open('rb') as f:
        data = f.read(_MAX_BYTES + 1)
    if len(data) > _MAX_BYTES:
        raise ValueError('PNG exceeds 32 MiB')
    if len(data) < 33 or not data.startswith(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR'):
        raise ValueError('expected a PNG with a complete header')
    w, h = struct.unpack_from('>II', data, 16)
    if not (1 <= w <= 8192 and 1 <= h <= 8192 and w * h <= 4096 ** 2):
        raise ValueError('PNG exceeds 8192 per side or 16 megapixels, or has an empty side')
    surface = cairo.ImageSurface.create_from_png(io.BytesIO(data))
    if surface.get_format() not in (cairo.FORMAT_ARGB32, cairo.FORMAT_RGB24):
        raise ValueError('expected an RGB or RGBA PNG')
    return surface, hashlib.sha256(data).hexdigest()


def _grid(surface, size):
    # Native-endian Cairo words are AARRGGBB. RGB24 has an unused high byte.
    w, h = surface.get_width(), surface.get_height()
    surface.flush()
    pixels = np.ndarray((h, w), dtype='=u4', buffer=surface.get_data(),
                        strides=(surface.get_stride(), 4))
    longest = max(w, h)
    scale = min(size, longest)
    rows = max(1, (h * scale + longest // 2) // longest)
    cols = max(1, (w * scale + longest // 2) // longest)
    y = np.arange(rows + 1) * h // rows
    x = np.arange(cols + 1) * w // cols
    area = np.diff(y)[:, None] * np.diff(x)[None, :]

    def channel(shift):
        """Bin premultiplied values and coverage separately, using every source pixel."""
        values = (pixels >> shift) & 255
        if rows < h:
            values = np.add.reduceat(values, y[:-1], axis=0, dtype=np.float64)
        if cols < w:
            values = np.add.reduceat(values, x[:-1], axis=1, dtype=np.float64)
        return values / area

    coverage = (channel(24) if surface.get_format() == cairo.FORMAT_ARGB32
                else np.full((rows, cols), 255.0))
    light = 2126 * channel(16) + 7152 * channel(8) + 722 * channel(0)
    return light, coverage


def _gaussian(values, sigma):
    if not sigma:
        return values
    r = math.ceil(3 * sigma)
    kernel = [math.exp(-0.5 * (i / sigma) ** 2) for i in range(-r, r + 1)]
    # Apply the same one-dimensional kernel on both axes. Normalisation cancels
    # when we divide the blurred light by the blurred coverage.
    for _ in range(2):
        pad = np.pad(values, ((r, r), (0, 0)), mode='edge')
        result = np.zeros_like(values, dtype=np.float64)
        for i, weight in enumerate(kernel):
            result += weight * pad[i:i + len(values)]
        values = result.T
    return values


def _quantise(light, coverage, tones, blur, alpha):
    # Cut the silhouette BEFORE blurring. Invisible colour cannot bleed into the art.
    visible = coverage >= alpha
    if not np.any(visible):
        raise ValueError('no visible cells at this alpha threshold and size')
    weight = _gaussian(np.where(visible, coverage, 0.), blur)[visible]
    light = _gaussian(np.where(visible, light, 0.), blur)[visible]
    grey = np.floor(255 * light / (10000 * weight) + 0.5).clip(0, 255)
    labels = np.full(coverage.shape, -1, np.int8)
    labels[visible] = grey.astype(np.int16) * tones // 256
    return labels


def _edges(mask):
    # Walk clockwise in screen coordinates, keeping the filled cell on the right.
    # One outgoing bit per direction at each grid vertex, including the far corner.
    h, w = mask.shape
    p = np.pad(mask, 1)
    outgoing = np.zeros((h + 1, w + 1), dtype=np.uint8)
    count = 0
    for bit, vertices, neighbour in (
            (1, outgoing[:-1, :-1], p[:-2, 1:-1]),  # east
            (2, outgoing[:-1, 1:], p[1:-1, 2:]),    # south
            (4, outgoing[1:, 1:], p[2:, 1:-1]),     # west
            (8, outgoing[1:, :-1], p[1:-1, :-2])):  # north
        boundary = mask & ~neighbour
        vertices[boundary] |= bit
        count += np.count_nonzero(boundary)
    return outgoing, count


def _corners(walk, pitch):
    # Drop only collinear intermediate points. Rotate to the top-leftmost vertex.
    points = [p for i, p in enumerate(walk)
              if p - walk[i - 1] != walk[(i + 1) % len(walk)] - p]
    start = points.index(min(points))
    return tuple((p % pitch, p // pitch) for p in points[start:] + points[:start])


def _rings(outgoing):
    pitch = outgoing.shape[1]
    step = (1, pitch, -1, -pitch)
    edges = bytearray(outgoing.tobytes())
    rings = []
    for origin in np.flatnonzero(outgoing).tolist():
        while edges[origin]:
            p = origin
            direction = (edges[p] & -edges[p]).bit_length() - 1
            walk = [p]
            seen = {p: 0}
            while True:
                edges[p] ^= 1 << direction
                p += step[direction]
                if p in seen:
                    # A hole can touch the exterior at a single point. Split off
                    # the cycle here so neither loop visits that vertex twice.
                    i = seen[p]
                    rings.append(_corners(walk[i:], pitch))
                    if p == origin:
                        break
                    for q in walk[i + 1:]:
                        del seen[q]
                    del walk[i + 1:]
                else:
                    seen[p] = len(walk)
                    walk.append(p)
                # Right first at a saddle keeps diagonally adjacent cells apart.
                choices = ((direction + 1) % 4, direction, (direction - 1) % 4)
                direction = next(d for d in choices if edges[p] & (1 << d))
    return tuple(sorted(rings))


def _layers(labels, tones):
    layers = []
    budget = _MAX_EDGES
    for level in range(tones):
        outgoing, count = _edges(labels == level)
        budget -= count
        if budget < 0:
            raise ValueError('too many edges, reduce --size or increase --blur')
        layers.append(_rings(outgoing))
    return tuple(layers)


def _svg_path(ring):
    x, y = ring[0]
    parts = [f'M{x} {y}']
    for u, v in ring[1:]:
        parts.append(f'V{v}' if u == x else f'H{u}')
        x = u
    return ''.join(parts) + 'Z'


def _path(ctx, layer):
    def path():
        """Append every ring with its original winding."""
        for ring in layer:
            C.poly(ctx, ring)
    return path


def _dots(ctx, path, width, height, colour, cell):
    # A fixed lattice in plate space moves with the shot. Clip to the exact
    # compound path, including its holes. Submit only one row of dots at a time.
    with C.clip(ctx, path):
        C.src(ctx, colour)
        for y in range(0, height, cell):
            for x in range(0, width, cell):
                ctx.new_sub_path()
                ctx.arc(x + cell / 2, y + cell / 2, cell * 0.4, 0, math.tau)
            ctx.fill()


@dataclass(frozen=True)
class Plates:
    """Exact closed grid paths grouped from dark to light, with a private source reference."""

    width: int
    height: int
    layers: tuple
    sha256: str
    source: str | None
    blur: float
    alpha: int
    size: int

    def json(self):
        """Return canonical UTF-8-ready JSON without the source pixels, name or file path."""
        record = {
            'format': _FORMAT, 'width': self.width, 'height': self.height, 'layers': self.layers,
            'SOURCE': {'sha256': self.sha256, 'ref': self.source},
            'blur': self.blur, 'alpha': self.alpha, 'size': self.size,
        }
        return json.dumps(record, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n'

    def svg(self, *, screen=None, cell=8):
        """Return a neutral geometry proof with one compound path per non-empty tone."""
        tones = len(self.layers)
        _screen(tones, screen, cell)
        shades = [round(255 * i / (tones - 1)) for i in range(tones)]
        fills = [f'rgb({s},{s},{s})' for s in shades]
        w, h = self.width, self.height
        lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
                 f'viewBox="0 0 {w} {h}" fill-rule="nonzero">']
        if screen is not None:
            lines.extend([
                f'<defs><pattern id="dots" patternUnits="userSpaceOnUse" width="{cell}" height="{cell}">',
                f'<rect width="{cell}" height="{cell}" fill="{fills[screen + 1]}"/>',
                f'<circle cx="{cell / 2:g}" cy="{cell / 2:g}" r="{cell * 0.4:g}" fill="{fills[screen - 1]}"/>',
                '</pattern></defs>',
            ])
            fills[screen] = 'url(#dots)'
        for i, layer in enumerate(self.layers):
            if layer:
                paths = ''.join(_svg_path(ring) for ring in layer)
                lines.append(f'<path id="tone-{i}" fill="{fills[i]}" d="{paths}"/>')
        return '\n'.join(lines + ['</svg>', ''])

    def draw(self, ctx, inks, *, screen=None, cell=8, outline=True, shadow=False):
        """Draw with the current look and one brand name per tone, darkest first in inks."""
        tones = len(self.layers)
        _screen(tones, screen, cell)
        if isinstance(inks, str) or len(inks) != tones or not all(isinstance(i, str) for i in inks):
            raise ValueError('give one brand colour name per tone, darkest first')
        colours = [style.CURRENT.col(i) for i in inks]  # validate before painting
        # Adjacent flat plates share fractional pixels when scaled or moved. On a
        # transparent layer their coverage adds. Blending them individually lets
        # the background show through a seam. Preserve the normal paint order for
        # outlines, shadows, hand-drawn edges and custom drawing manners.
        flat = (not shadow and not (outline and style.CURRENT.outline)
                and not style.CURRENT.manner and not C.hand_on()
                and all(c[3] == 1 for c in colours)
                and ctx.get_antialias() != cairo.ANTIALIAS_NONE
                and ctx.get_operator() == cairo.OPERATOR_OVER)
        previous = ctx.copy_path()
        ctx.save()
        try:
            ctx.new_path()
            ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
            indices = [i for i in reversed(range(tones)) if self.layers[i]]
            if flat:
                # Screen first, so the dots change only this tone's colour.
                indices.sort(key=lambda i: i != screen)
                ctx.rectangle(-1, -1, self.width + 2, self.height + 2)
                ctx.clip()
                ctx.push_group()
                ctx.reset_clip()
            try:
                for i in indices:
                    if flat:
                        ctx.set_operator(cairo.OPERATOR_ADD)
                    path = _path(ctx, self.layers[i])
                    fill = inks[i + 1] if i == screen else inks[i]
                    look.block(ctx, path, fill, outline=outline, shadow=shadow)
                    if i == screen:
                        if flat:
                            ctx.set_operator(cairo.OPERATOR_ATOP)
                        _dots(ctx, path, self.width, self.height, colours[i - 1], cell)
            finally:
                if flat:
                    ctx.pop_group_to_source()
            if flat:
                ctx.paint()
        finally:
            ctx.restore()
            ctx.new_path()
            ctx.append_path(previous)


def _trace(surface, digest, tones, blur, alpha, size, source):
    _options(tones, blur, alpha, size, source)
    light, coverage = _grid(surface, size)
    labels = _quantise(light, coverage, tones, blur, alpha)
    h, w = labels.shape
    return Plates(w, h, _layers(labels, tones), digest, source, float(blur), alpha, size)


def trace_png(path, *, tones=4, blur=1.5, alpha=128, size=512, source=None):
    """Trace a rights-cleared film PNG once, using a bounded working grid and hard alpha cut."""
    return _trace(*_read_png(path), tones, blur, alpha, size, source)


def _decode_layers(layers, w, h):
    # Validate the bounded integer geometry before it reaches Cairo or SVG.
    budget = _MAX_EDGES
    result = []
    for layer in layers:
        if not isinstance(layer, list):
            raise ValueError('expected a list of rings per tone')
        rings = []
        for ring in layer:
            if not isinstance(ring, list) or len(ring) < 4 or len(ring) > budget:
                raise ValueError('invalid ring length')
            points = []
            for point in ring:
                if not (isinstance(point, list) and len(point) == 2
                        and _integer(point[0], 0, w) and _integer(point[1], 0, h)):
                    raise ValueError('invalid plate point')
                points.append(tuple(point))
            if len(set(points)) != len(points):
                raise ValueError('repeated ring vertex')
            for i, (x, y) in enumerate(points):
                u, v = points[i - 1]
                if (u == x) == (v == y):
                    raise ValueError('expected a horizontal or vertical edge')
                budget -= abs(u - x) + abs(v - y)
            if budget < 0:
                raise ValueError('too many plate edges')
            rings.append(tuple(points))
        result.append(tuple(rings))
    if not any(result):
        raise ValueError('empty trace')
    return tuple(result)


def load(path):
    """Read this module's private plates JSON once, outside the frame loop."""
    with Path(path).open('rb') as f:
        data = f.read(_MAX_BYTES + 1)
    if len(data) > _MAX_BYTES:
        raise ValueError('plates file too large')
    try:
        d = json.loads(data)
        if d['format'] != _FORMAT or not isinstance(d['layers'], list):
            raise ValueError('unsupported plates format')
        digest, source = d['SOURCE']['sha256'], d['SOURCE']['ref']
        if not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest):
            raise ValueError('invalid source fingerprint')
        blur, alpha, size = d['blur'], d['alpha'], d['size']
        _options(len(d['layers']), blur, alpha, size, source)
        w, h = d['width'], d['height']
        if not (_integer(w, 1, size) and _integer(h, 1, size)):
            raise ValueError('invalid plate dimensions')
        return Plates(w, h, _decode_layers(d['layers'], w, h), digest, source, float(blur), alpha, size)
    except (KeyError, TypeError, RecursionError) as exc:
        raise ValueError('malformed plates file') from exc


def _proof(original, plates, inks, screen, cell):
    # Two equally sized 320 px phone views with room for the look's outline.
    sheet = cairo.ImageSurface(cairo.FORMAT_ARGB32, 656, 328)
    ctx = cairo.Context(sheet)
    C.src(ctx, style.CURRENT.col('bg'))
    ctx.paint()
    for col, (w, h) in enumerate(((original.get_width(), original.get_height()),
                                  (plates.width, plates.height))):
        k = 304 / max(w, h)
        with C.at(ctx, col * 328, 0):
            ctx.rectangle(4, 4, 320, 320)
            ctx.clip()
            with C.at(ctx, 164 - k * w / 2, 164 - k * h / 2, scale=k):
                if col == 0:
                    ctx.set_source_surface(original, 0, 0)
                    ctx.paint()
                else:
                    plates.draw(ctx, inks, screen=screen, cell=cell)
    out = io.BytesIO()
    sheet.write_to_png(out)
    return out.getvalue()


def _write(files):
    # Check the entire batch first. Exclusive opens also guard against a race.
    targets = [p.resolve() for p, _ in files]
    if len(set(targets)) != len(files):
        raise ValueError('output paths must be distinct')
    for path, _ in files:
        if path.exists() or path.is_symlink():
            raise ValueError(f'refusing to replace {path}')
        if path.parent == Path('out') and path.parent.is_symlink():
            raise ValueError('refusing a linked out directory')
        if not path.parent.is_dir() and (path.parent != Path('out') or path.parent.exists()):
            raise ValueError(f'output directory missing for {path}')
    for path, data in files:
        if path.parent == Path('out'):
            path.parent.mkdir(mode=0o700, exist_ok=True)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0)
        with os.fdopen(os.open(path, flags, 0o600), 'wb') as f:
            f.write(data)


def main(argv=None):
    """Trace one PNG to new local JSON, with optional SVG and private phone review."""
    parser = argparse.ArgumentParser(description=_RIGHTS)
    parser.add_argument('png', type=Path)
    parser.add_argument('--out', type=Path, help='new JSON path (default out/<stem>.plates.json)')
    parser.add_argument('--source', help='private rights record ID, no personal details')
    parser.add_argument('--tones', type=int, default=4, help='2 to 16, default 4')
    parser.add_argument('--blur', type=float, default=1.5, help='sigma in grid cells, 0 to disable')
    parser.add_argument('--alpha', type=int, default=128, help='minimum cell coverage, 1 to 255')
    parser.add_argument('--size', type=int, default=512, help='longest grid side, at most 1024')
    parser.add_argument('--svg', type=Path, help='new neutral SVG path')
    parser.add_argument('--proof', type=Path, help='new private PNG containing the source and the branded trace')
    parser.add_argument('--brand', type=Path, help='film brand.json for --proof')
    parser.add_argument('--inks', help='comma-separated brand names, darkest first, for --proof')
    parser.add_argument('--screen', type=int, help='middle tone index for dots in the previews, darkest is 0')
    parser.add_argument('--cell', type=int, default=8, help='dot spacing in grid units, default 8')
    args = parser.parse_args(argv)
    if args.proof and not (args.brand and args.inks):
        parser.error('--proof requires --brand and --inks')
    if not args.proof and (args.brand or args.inks is not None):
        parser.error('--brand and --inks require --proof')
    if args.screen is not None and not (args.svg or args.proof):
        parser.error('--screen needs --svg or --proof, the JSON stays independent of the look')
    try:
        _options(args.tones, args.blur, args.alpha, args.size, args.source)
        _screen(args.tones, args.screen, args.cell)
        surface, digest = _read_png(args.png)
        plates = _trace(surface, digest, args.tones, args.blur, args.alpha, args.size, args.source)
        target = args.out or Path('out') / (args.png.stem + '.plates.json')
        files = [(target, plates.json().encode('utf-8'))]
        if args.svg:
            files.append((args.svg, plates.svg(screen=args.screen, cell=args.cell).encode('utf-8')))
        if args.proof:
            before = style.CURRENT
            try:
                style.load(args.brand)
                inks = [s.strip() for s in args.inks.split(',')]
                files.append((args.proof, _proof(surface, plates, inks, args.screen, args.cell)))
            finally:
                style.use(before)
        _write(files)
    except (OSError, ValueError, KeyError, cairo.Error) as exc:
        parser.error(str(exc))
    print(f'{target} ({plates.width} x {plates.height}, {len(plates.layers)} tones)')
    print(_RIGHTS, file=sys.stderr)


if __name__ == '__main__':
    main()
