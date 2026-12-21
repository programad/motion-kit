"""Physical sense: the check that runs before every preview. It asks of each shot what a viewer asks without
thinking: can this person use that thing, does every thing stand on something, does the hand hold what it holds,
is the nearer thing drawn in front, does each move have a cause.

    python -m motionkit.sense film.py              # crops + findings in out/sense/, fails until it is all sound
    python -m motionkit.sense film.py --shots 3,4   # only some shots

What it does:
1. Draws three moments of every shot at FULL size and crops, at 100 %, every place worth a close look that the
   kit noted while drawing (C.focus): each hand of each person, every held thing, every screen and every thing on a
   desk (figure.person and workdesk note them themselves). Close crops are where the desk film's notes were: a
   finger across a mug's edge, a stand crossing a bezel, are invisible on a quarter-size contact sheet.
2. Collects what the kit can judge by itself: workdesk's staging checks (the screen faces the eyes and is at
   reading distance, the hands reach the keys, the desk top is under the forearms, the seat under the hips, the
   feet on the floor, nothing on the desk off its top or inside another thing, layer order) and the grip checks of
   every held thing.
3. Writes `sense.md` beside the film the first time, one block per shot with the QUESTIONS below, and fails until
   every question of every shot has an answer written under it (`- yes: ...`, `- n/a: ...` or `- fixed: ...`), looked
   up on the crops. An answer that starts with `- no` fails too: fix the shot first.

Why (docs/postmortems/2026-12-11-desk-monitor-grip.md): seven review rounds on one desk scene that had passed every
frame check. None of the checks asked who faces what, what stands on what, or what a hand holds.
"""
import math
import os
import re
import sys
import cairo
from . import core as C

QUESTIONS = [
    ('use', 'Who uses what here? Does each person FACE the thing they use (a screen toward the eyes, a keyboard under '
            'the hands) and can they REACH it? Is nobody beside a screen that faces the camera?'),
    ('support', 'What does every thing stand, hang or lie on? Is its foot ON that surface (on a desk top seen from '
                'above, not on its far edge line), with nothing floating and nothing sunk into it?'),
    ('hold', 'What does each hand hold? Is the thing in the palm, sized for the hand, the fingers wrapping from '
             'OUTSIDE its outline and ending on it (never starting inside it, never passing through it)?'),
    ('order', 'Layer order: is every nearer thing drawn in front (a stand behind its screen, the desk top over the '
              'legs and under the forearms, a held phone behind the head when seen from behind)?'),
    ('camera', 'One camera: are people, furniture and devices seen from the same angle (a desk seen from above shows '
               'its top; a turned person sits at a desk turned the same way)? Proportions: a mug, a phone, a desk '
               'and a chair the right size for the person (workdesk.REAL_CM / BY_HAND)?'),
    ('motion', 'Does every move have a cause (a push, a hand, wind, a reaction), start from rest and end at rest, and '
               'does a turned or warped thing stay steady while the camera moves (no shimmer)?'),
]


def _crop(fr, x, y, r, cell=300):
    """a square crop of frame fr (h, w, 4 BGRA uint8) around (x, y), at least 140 px, scaled to cell"""
    import numpy as np
    h, w = fr.shape[:2]
    half = int(max(70, min(420, r * 1.25)))
    x0, y0 = int(x) - half, int(y) - half
    out = np.zeros((2 * half, 2 * half, 4), np.uint8)
    out[..., 3] = 255
    sx0, sy0, sx1, sy1 = max(0, x0), max(0, y0), min(w, x0 + 2 * half), min(h, y0 + 2 * half)
    if sx1 > sx0 and sy1 > sy0:
        out[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0] = fr[sy0:sy1, sx0:sx1]
    img = cairo.ImageSurface.create_for_data(bytearray(out.tobytes()), cairo.FORMAT_ARGB32, 2 * half, 2 * half)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, cell, cell)
    c = cairo.Context(s)
    k = cell / (2 * half)
    c.scale(k, k)
    c.set_source_surface(img, 0, 0)
    c.get_source().set_filter(cairo.FILTER_GOOD if k < 1 else cairo.FILTER_NEAREST)
    c.paint()
    return s, k


def _merge(foc):
    """focus points closer than their radius merged (a hand and the mug in it are one crop)"""
    out = []
    for x, y, r, what in foc:
        for o in out:
            if math.hypot(o[0] - x, o[1] - y) < max(o[2], r) * 0.5:
                o[3].append(what); o[2] = max(o[2], r)
                break
        else:
            out.append([x, y, r, [what]])
    return out


def look(film, outdir=None, shots=None, at=(0.2, 0.5, 0.85), cell=300, cols=6):
    """draw and crop; returns (sheets, problems by shot)"""
    from . import render, workdesk
    m = render.load(film)
    outdir = outdir or os.path.join(os.path.dirname(os.path.abspath(film)), 'out', 'sense')
    os.makedirs(outdir, exist_ok=True)
    sheets, found = [], {}
    for i, (t0, t1, fn) in enumerate(m.SHOTS):
        if shots and (i + 1) not in shots:
            continue
        name = getattr(fn, '__name__', f'shot{i + 1}')
        cells, probs = [], []
        for a in at:
            t = t0 + (t1 - t0) * a
            C.FOCUS = []
            workdesk.PROBLEMS[:] = []
            try:
                fr = render.frame(min(t, m.DUR - 1e-3), 1.0)
                foc = list(C.FOCUS)
            finally:
                C.FOCUS = None
            probs += [f'{t:.2f}s {p}' for p in workdesk.PROBLEMS]
            for x, y, r, whats in _merge(foc):
                if -r < x < C.W + r and -r < y < C.H + r:
                    img, k = _crop(fr, x, y, r, cell)
                    cells.append((img, f'{t:.2f}s ' + ', '.join(sorted(set(whats)))[:44], k))
        found[(i + 1, name)] = sorted(set(probs))
        if not cells:
            continue
        rows = math.ceil(len(cells) / cols)
        lab = 26
        S = cairo.ImageSurface(cairo.FORMAT_ARGB32, cols * (cell + 8) + 8, rows * (cell + lab + 8) + 48)
        c = cairo.Context(S)
        c.set_source_rgb(0.12, 0.12, 0.14); c.paint()
        c.set_source_rgb(0.95, 0.95, 0.95)
        c.select_font_face('Sans', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(20)
        c.move_to(10, 30); c.show_text(f'shot {i + 1} {name}  {t0:.2f}-{t1:.2f}s   close crops (scale shown; 1.00 = full size)')
        c.set_font_size(13)
        for j, (img, label, k) in enumerate(cells):
            x, y = 8 + (j % cols) * (cell + 8), 48 + (j // cols) * (cell + lab + 8)
            c.set_source_surface(img, x, y); c.paint()
            c.set_source_rgb(0.9, 0.9, 0.9); c.move_to(x + 2, y + cell + 17); c.show_text(f'{label}  x{k:.2f}')
        p = os.path.join(outdir, f'shot-{i + 1:02d}.png')
        S.write_to_png(p)
        sheets.append(p)
    return sheets, found


def template(m, found):
    """the sense.md to fill in: every shot with the QUESTIONS and an empty answer"""
    out = ['# Physical sense', '',
           'Answer every question under each shot from its close crops (`out/sense/shot-NN.png`), one line that '
           'starts with `- yes:`, `- n/a:` or `- fixed:` and says what you looked at. `python -m motionkit.sense` '
           'fails on an empty answer or one that starts with `- no`.', '']
    for i, (t0, t1, fn) in enumerate(m.SHOTS):
        name = getattr(fn, '__name__', f'shot{i + 1}')
        out += [f'## Shot {i + 1} {name} ({t0:.2f}-{t1:.2f}s)', '']
        for key, q in QUESTIONS:
            out += [f'**{key}**: {q}', '- ', '']
    return '\n'.join(out)


def answers(text):
    """{shot number: {question key: answer}} from a sense.md"""
    res, shot, key = {}, None, None
    for line in text.splitlines():
        mm = re.match(r'##\s+Shot\s+(\d+)', line)
        if mm:
            shot = int(mm.group(1)); res[shot] = {}; key = None
            continue
        mm = re.match(r'\*\*(\w+)\*\*', line)
        if mm and shot is not None:
            key = mm.group(1); res[shot][key] = ''
            continue
        if key and line.strip().startswith('-'):
            res[shot][key] = (res[shot][key] + ' ' + line.strip()[1:].strip()).strip()
    return res


def loose_hands(path):
    """lines of a film that draw a person's hands again in a clip of their own: the hands float with no arm (owner,
    14 Dec: "Some hands are disconnected from arms."); figure.arms_over redraws the forearm with each hand"""
    src = open(path, encoding='utf-8').read().split('\n')
    out = []
    for i, l in enumerate(src):
        if 'clip(' in l and re.search(r"arc\([^)]*\b(ax|bx|hx|hand)", l):
            out.append((i + 1, 'a hand redrawn in a round clip floats without its arm: use figure.arms_over'))
    return out


def main(argv=None):
    """the command: crops, the kit's own findings, and the answers in sense.md"""
    import argparse
    ap = argparse.ArgumentParser(description='physical sense of every shot: close crops, staging checks, answers')
    ap.add_argument('film')
    ap.add_argument('--shots', help='comma-separated shot numbers (from 1)')
    ap.add_argument('--out', help='folder for the crops (default: out/sense beside the film)')
    a = ap.parse_args(argv)
    shots = {int(x) for x in a.shots.split(',')} if a.shots else None
    sheets, found = look(a.film, a.out, shots)
    from . import render
    m = render._film
    bad = [f'{a.film}:{n}: {why}' for n, why in loose_hands(a.film)]
    for (n, name), probs in found.items():
        for p in probs:
            bad.append(f'shot {n} {name}: {p}')
    path = os.path.join(os.path.dirname(os.path.abspath(a.film)), 'sense.md')
    if not os.path.exists(path):
        with open(path, 'w', encoding='utf-8') as f:
            f.write(template(m, found))
        bad.append(f'sense.md written: answer every question from the crops, then run this again')
    else:
        with open(path, encoding='utf-8') as f:
            ans = answers(f.read())
        for (n, name) in found:
            got = ans.get(n)
            if got is None:
                bad.append(f'shot {n} {name}: no block in sense.md (the shot list changed? delete sense.md to start again)')
                continue
            for key, _ in QUESTIONS:
                v = got.get(key, '')
                if not v:
                    bad.append(f'shot {n} {name}: "{key}" has no answer')
                elif re.match(r'(?i)no\b', v):
                    bad.append(f'shot {n} {name}: "{key}" says no: {v[:80]}')
                elif not re.match(r'(?i)(yes|n/a|fixed)\b', v):
                    bad.append(f'shot {n} {name}: "{key}" must start with yes, n/a or fixed')
    print('\n'.join(sheets))
    if bad:
        print('\n'.join(bad))
        print(f'sense: {len(bad)} to fix')
        return 1
    print('sense: every shot makes physical sense')
    return 0


if __name__ == '__main__':
    sys.exit(main())
