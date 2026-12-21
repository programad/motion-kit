"""Cut a tall review sheet into short, wide pictures a person can read on a phone or in a chat.

    python -m motionkit.sheets out/sheet.png            # writes out/sheet-1.png, out/sheet-2.png ... beside it
    python -m motionkit.sheets out/*.png --shape 0.5    # each part at most half as tall as it is wide

A chat shows a picture as wide as the screen and does not zoom into a tall one, so one tall sheet cannot be read
(owner, 14 Dec 2026). The cuts fall in the widest empty band between two rows, never through a picture or its label.
"""
import argparse
import os

import cairo
import numpy as np


def bands(pixels, tol=3):
    """[(first row, last row + 1)] of the empty bands of a picture: rows of one flat colour from edge to edge"""
    rows = pixels.reshape(pixels.shape[0], -1, 4)[..., :3]
    flat = np.concatenate([[False], ((rows.max(1).astype(int) - rows.min(1)) <= tol).all(1), [False]])
    turns = np.flatnonzero(flat[1:] != flat[:-1])
    return list(zip(turns[::2].tolist(), turns[1::2].tolist()))


def cuts(height, width, empty, shape=0.62):
    """the rows to cut at, so each part is at most `shape` times as tall as it is wide: the widest empty band in the
    lower half of what fits; where one picture is taller than that, the next band below it"""
    out, y, most = [], 0, int(width * shape)
    while height - y > most:
        mids = [((a + b) // 2, b - a) for a, b in empty if a > y and b < height]
        fit = [m for m in mids if y + most // 2 <= m[0] <= y + most]
        cut = max(fit, key=lambda m: (m[1], m[0]))[0] if fit else min((m[0] for m in mids if m[0] > y + most // 2), default=None)
        if cut is None:
            break
        out.append(cut)
        y = cut
    return out


def split(path, shape=0.62):
    """cut the PNG at `path` into parts beside it (name-1.png, name-2.png ...); returns their paths, or [path] when
    the picture is short and wide already"""
    s = cairo.ImageSurface.create_from_png(path)
    w, h = s.get_width(), s.get_height()
    img = np.ndarray((h, w, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
    ys = cuts(h, w, bands(img), shape)
    if not ys:
        return [path]
    out = []
    for i, (a, b) in enumerate(zip([0] + ys, ys + [h])):
        part = cairo.ImageSurface(cairo.FORMAT_RGB24, w, b - a)
        ctx = cairo.Context(part)
        ctx.set_source_surface(s, 0, -a); ctx.paint()
        out.append(f'{os.path.splitext(path)[0]}-{i + 1}.png')
        part.write_to_png(out[-1])
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('png', nargs='+')
    ap.add_argument('--shape', type=float, default=0.62, help='the most a part may be tall, as a share of its width')
    a = ap.parse_args()
    for p in a.png:
        print('\n'.join(split(p, a.shape)))
