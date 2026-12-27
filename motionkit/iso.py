"""Opaque boxes in a true 30-degree isometric view. The unit is the length of a projected edge.

    from motionkit import iso
    iso.draw(ctx, 460, 240, 48, [((0, 2, 0), (1, 6, 1), 'primary'),
                                 ((1, 0, 0), (2, 3, 1), 'secondary')])

X goes down-right, Y down-left, Z up. Use a flat brand. Boxes can touch or float but must
have disjoint interiors. Use one call for all the boxes that can obscure each other.
"""
import heapq
import math

import cairo

from . import core as C, style
from .vehicles import Cam, box3


def camera(x, y, unit):
    """An orthographic Cam with the world origin at (x, y) and three equally long projected axes."""
    if not all(math.isfinite(v) for v in (x, y, unit)) or unit <= 0:
        raise ValueError('expected a finite origin and a positive edge length')
    return Cam(x, y, unit * math.sqrt(1.5), math.pi / 4, math.atan(1 / math.sqrt(2)))


def _box(lo, hi, colour):
    lo, hi = tuple(lo), tuple(hi)
    if len(lo) != 3 or len(hi) != 3 or not all(math.isfinite(v) for v in lo + hi):
        raise ValueError('each box needs two finite XYZ corners')
    a, b, _ = sorted(h - l for l, h in zip(lo, hi))
    # Cam.faces tests the unnormalised face normal against 1e-9.
    if a <= 0 or 2 * a * b <= 1e-9 * math.sqrt(3):
        raise ValueError('each box must have positive dimensions and projectable faces')
    rgba = style.CURRENT.col(colour)
    if len(rgba) != 4 or rgba[3] != 1:
        raise ValueError('expected an opaque brand colour or RGBA tuple')
    return lo, hi, rgba


def _plan(boxes):
    """Return (index, nearer boxes already painted) pairs. An ordinary layer needs no clip."""
    n = len(boxes)
    keys = [(sum(lo), lo, hi) for lo, hi, _ in boxes]
    if all(l == int(l) and h - l == 1 for lo, hi, _ in boxes for l, h in zip(lo, hi)):
        if len({lo for lo, _, _ in boxes}) != n:
            raise ValueError('overlapping boxes')
        # On a shared ray every grid coordinate of the nearer voxel is >= the farther one.
        return [(i, ()) for i in sorted(range(n), key=keys.__getitem__)]

    incoming = [set() for _ in boxes]
    outgoing = [[] for _ in boxes]
    for i, (lo, hi, _) in enumerate(boxes):
        for j in range(i):
            other_lo, other_hi, _ = boxes[j]
            # For points on the same ray, other - point = t * (1, 1, 1). Intersect
            # the three open intervals for t. Only strictly positive area matters.
            lower = max(a - b for a, b in zip(other_lo, hi))
            upper = min(a - b for a, b in zip(other_hi, lo))
            if lower >= upper:
                continue
            if lower < 0 < upper:
                raise ValueError('overlapping boxes')
            far, near = (i, j) if lower >= 0 else (j, i)
            incoming[near].add(far)
            outgoing[far].append(near)

    pending = set(range(n))
    ready = [(keys[i], i) for i in pending if not incoming[i]]
    heapq.heapify(ready)
    cover = [[] for _ in boxes]
    order = []
    while pending:
        if ready:
            _, i = heapq.heappop(ready)
        else:
            # Floating beams can obscure each other in a cycle. Paint one early and
            # exclude its silhouette from each farther box still waiting to draw.
            i = min(pending, key=lambda k: (len(incoming[k]), keys[k]))
            for far in incoming[i]:
                cover[far].append(i)
        pending.remove(i)
        order.append((i, cover[i]))
        for near in outgoing[i]:
            if near in pending:
                incoming[near].remove(i)
                if not incoming[near]:
                    heapq.heappush(ready, (keys[near], near))
    return order


def _hull(cam, box):
    (x, y, z), (X, Y, Z), _ = box
    return [cam.p(p) for p in ((x, y, Z), (X, y, Z), (X, y, z),
                               (X, Y, z), (x, Y, z), (x, Y, Z))]


def _exclude(ctx, cam, box, covers):
    # Intersect one complement at a time. One even-odd path for every blocker
    # together would incorrectly paint the overlap of two blockers.
    xs, ys = zip(*_hull(cam, box))
    rule = ctx.get_fill_rule()
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    for other in covers:
        ctx.new_path()
        ctx.rectangle(min(xs) - 1, min(ys) - 1, max(xs) - min(xs) + 2, max(ys) - min(ys) + 2)
        C.poly(ctx, _hull(cam, other))
        ctx.clip()
    ctx.set_fill_rule(rule)


def _begin_layer(ctx, cam, boxes):
    # Keep temporary surfaces local to the boxes, including when the target is unbounded.
    xs, ys = zip(*(p for b in boxes for p in _hull(cam, b)))
    ctx.new_path()
    ctx.rectangle(min(xs) - 2, min(ys) - 2, max(xs) - min(xs) + 4, max(ys) - min(ys) + 4)
    ctx.clip()
    ctx.push_group()
    # Apply the caller's clip once, on compositing the bounded layer.
    ctx.reset_clip()


def _paint(ctx, cam, box, covers, smooth):
    if not smooth:
        if covers:
            _exclude(ctx, cam, box, covers)
        return box3(ctx, cam, *box)

    # Adjacent faces own complementary fractions of a pixel. Adding them on a transparent
    # layer preserves coverage. Normal alpha blending would expose the background between them.
    _begin_layer(ctx, cam, [box])
    try:
        ctx.set_operator(cairo.OPERATOR_ADD)
        faces = box3(ctx, cam, *box)
    finally:
        ctx.pop_group_to_source()
    if not covers:
        ctx.paint()
        return faces

    ctx.save()
    try:
        _exclude(ctx, cam, box, covers)
        ctx.paint()
    finally:
        ctx.restore()
    # Along a cut the near edge and its inverse mask are both fractional. Put the far
    # colour behind that seam only. The group source is transparent outside the far box.
    ctx.set_operator(cairo.OPERATOR_DEST_OVER)
    ctx.set_antialias(cairo.ANTIALIAS_NONE)
    ctx.new_path()
    for other in covers:
        C.poly(ctx, _hull(cam, other))
    ctx.identity_matrix()
    ctx.set_dash([])
    ctx.set_line_width(2)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()
    return faces


def draw(ctx, x, y, unit, boxes):
    """Draw (lo, hi, colour) boxes and return each box's projected face polygons in input order.

    Polygons are anchors before occlusion, like box3. Aligned unit voxels take O(n log n).
    Mixed sizes take O(n²) pair checks. Flat, opaque, outline-free brands only. For hard-edged
    pixel art use Cairo's ANTIALIAS_NONE to skip the small per-box compositing layers.
    """
    s = style.CURRENT
    if s.outline or s.manner or C.hand_on() or s.paper[3] != 1 or s.ink[3] != 1:
        raise ValueError('isometric boxes need a flat, opaque brand without outlines')
    cam = camera(x, y, unit)
    boxes = [_box(*box) for box in boxes]
    order = _plan(boxes)
    faces = [None] * len(boxes)
    path = ctx.copy_path()
    smooth = ctx.get_antialias() != cairo.ANTIALIAS_NONE
    isolate = smooth and any(near for _, near in order)
    ctx.save()
    try:
        ctx.set_operator(cairo.OPERATOR_OVER)
        if isolate:
            _begin_layer(ctx, cam, boxes)
        try:
            for i, blocked in order:
                ctx.save()
                try:
                    faces[i] = _paint(ctx, cam, boxes[i], [boxes[j] for j in blocked], smooth)
                finally:
                    ctx.restore()
        finally:
            if isolate:
                ctx.pop_group_to_source()
        if isolate:
            ctx.paint()
    finally:
        ctx.restore()
        ctx.new_path()
        ctx.append_path(path)
    return faces
