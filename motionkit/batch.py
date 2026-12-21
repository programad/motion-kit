"""Render one template many times: one video per row of a CSV or JSON file.

    python -m motionkit.batch examples/thank-you/film.py examples/thank-you/customers.csv --check
    python -m motionkit.batch examples/thank-you/film.py examples/thank-you/customers.csv --sheet out/variants.png
    python -m motionkit.batch examples/thank-you/film.py examples/thank-you/customers.csv --out out/thank-you --max-mb 28

Every row is checked first against template.json (fields, limits, files) and then by the film's own checks
(safe area, cuts, hook...), drawn with that row's values. Nothing renders until every row passes, so a name that
is too long is found before the first minute of rendering, not after the tenth video. Rows render one after
another, each in its own process, into <out>/<name>.mp4; the name comes from the template's "file_name" field.
"""
import argparse, csv, json, os, re, subprocess, sys, unicodedata
from . import template

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rows(path):
    """the rows of a .csv (a header line, then one version a line) or a .json (a list of objects)"""
    if path.lower().endswith('.json'):
        with open(path, encoding='utf-8-sig') as f:
            return json.load(f)
    with open(path, newline='', encoding='utf-8-sig') as f:
        return [{k.strip(): v for k, v in r.items() if k is not None} for r in csv.DictReader(f)]


def slug(s):
    """a file name from a value: 'Moss & Mallow' -> 'moss-mallow', 'João' -> 'joao'"""
    s = ''.join(c for c in unicodedata.normalize('NFKD', str(s)) if not unicodedata.combining(c))
    s = re.sub(r'[^a-z0-9]+', '-', s.lower().replace('&', ' ')).strip('-')
    return s or 'version'


def run(film, row, *args):
    """the kit's renderer on the film with one row's values; returns (exit code, output)"""
    env = dict(os.environ, **{template.ENV: json.dumps(row)})
    r = subprocess.run([sys.executable, '-m', 'motionkit.render', film, *args], cwd=ROOT, env=env,
                       capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def stack(paths, out):
    """one picture of several sheets, one above the other"""
    import cairo
    ims = [cairo.ImageSurface.create_from_png(p) for p in paths]
    w, h = max(i.get_width() for i in ims), sum(i.get_height() for i in ims)
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    ctx = cairo.Context(s)
    ctx.set_source_rgb(0.1, 0.1, 0.12); ctx.paint()
    y = 0
    for i in ims:
        ctx.set_source_surface(i, 0, y); ctx.paint(); y += i.get_height()
    s.write_to_png(out)


def main():
    """check every row, then render or draw each version"""
    ap = argparse.ArgumentParser(description='render one template once per row of a CSV or JSON file')
    ap.add_argument('film'); ap.add_argument('data')
    ap.add_argument('--check', action='store_true', help='check every row and stop')
    ap.add_argument('--sheet', help='write one strip of frames per row, stacked, to this PNG')
    ap.add_argument('--frames', help='times for --sheet (default: the middle of every shot)')
    ap.add_argument('--out', help='render every row into this folder')
    ap.add_argument('--max-mb', type=float, help='also write a copy under this many MiB per video')
    ap.add_argument('--only', help='only the row whose file name is this')
    a = ap.parse_args()
    film = os.path.abspath(a.film)
    folder = os.path.dirname(film)
    sp = template.spec(folder)
    base = os.path.dirname(os.path.abspath(a.data))
    data = rows(a.data)
    key = sp.get('file_name') or next(iter(sp['fields']))
    jobs = []
    for i, r in enumerate(data, 1):
        r = {k: v for k, v in r.items() if v is not None and str(v).strip() != ''}
        name = slug(r.get(key) or f'version-{i}')
        if a.only and name != a.only:
            continue
        bad = template.problems(sp, r, base)
        full = template.fill(sp, r, base) if not bad else None
        jobs.append((i, name, full, bad))
    if not jobs:
        known = ', '.join(slug(r.get(key) or f'version-{i}') for i, r in enumerate(data, 1))
        sys.exit(f'no row is called "{a.only}"; the rows are: {known}' if a.only and data else f'{a.data}: no rows')
    names = [n for _, n, _, _ in jobs]
    dup = {n for n in names if names.count(n) > 1}
    bad_rows = [(i, n, b + ([f'two rows make the file name "{n}"'] if n in dup else [])) for i, n, _, b in jobs]
    bad_rows = [x for x in bad_rows if x[2]]
    for i, n, b in bad_rows:
        print(f'row {i} ({n}):\n  ' + '\n  '.join(b))
    if bad_rows:
        sys.exit(f'{len(bad_rows)} of {len(jobs)} rows do not fit the template: nothing rendered')
    print(f'{len(jobs)} rows fit the template. Checking each version...')
    failed = 0
    for i, name, vals, _ in jobs:
        code, out = run(film, vals, '--check')
        print(f'  {name}: ' + ('ok' if code == 0 else 'FAILED\n' + '\n'.join('    ' + ln for ln in out.splitlines()[-12:])))
        failed += code != 0
    if failed:
        sys.exit(f'{failed} of {len(jobs)} versions fail the checks: nothing rendered')
    if a.check:
        return 0
    if a.sheet:
        tmp = os.path.join(os.path.dirname(os.path.abspath(a.sheet)), 'batch-sheets')
        os.makedirs(tmp, exist_ok=True)
        parts = []
        for i, name, vals, _ in jobs:
            p = os.path.join(tmp, f'{name}.png')
            args = ['--sheet', p, '--cols', '6', '--tw', '400'] + (['--frames', a.frames] if a.frames else [])
            code, out = run(film, vals, *args)
            if code:
                sys.exit(out)
            parts.append(p)
        stack(parts, os.path.abspath(a.sheet))
        print(f'{a.sheet}: one strip per row, in the order of the data')
    if a.out:
        for i, name, vals, _ in jobs:
            args = ['--out', os.path.join(os.path.abspath(a.out), f'{name}.mp4')] + (['--max-mb', str(a.max_mb)] if a.max_mb else [])
            code, out = run(film, vals, *args)
            print(out if code == 0 else f'{name}: FAILED\n{out}')
            if code:
                sys.exit(1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
