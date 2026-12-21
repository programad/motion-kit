"""What the kit can already draw and do, so that nothing is drawn twice.

    python -m motionkit.catalog                 # everything, file by file
    python -m motionkit.catalog star            # only what matches every word given (name, file or description)
    python -m motionkit.catalog --missing       # public functions that have no description yet
    python -m motionkit.catalog --no-films      # leave out films/, which git ignores and stays on your computer

It reads the code and imports nothing: every public function and class of motionkit/ and of the files beside each
film (cast.py, props.py ...), with the first line of its docstring. A film file (one that sets SHOTS) is left
out: its shots belong to that film. So a drawing joins the library the moment it is moved out of a film into
cast.py or motionkit/ and given a one-line docstring.
"""
import argparse, ast, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'tests', 'out', 'fonts', 'audio', 'timing', 'docs', 'venv', 'node_modules', '__pycache__'}
SKIP_FILES = {'__init__.py', 'render.py', 'catalog.py'}


def _first_line(node):
    d = ast.get_docstring(node)
    return d.strip().split('\n')[0].strip() if d else ''


def _sig(fn, drop_self=False):
    a = ast.unparse(fn.args)
    if drop_self:
        a = ', '.join(p for p in a.split(', ') if p != 'self')
    return f'{fn.name}({a})'


def entries(path):
    """[(signature, description)] of one Python file, or None for a film file"""
    with open(path, encoding='utf-8') as f:
        tree = ast.parse(f.read())
    for n in tree.body:
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'SHOTS' for t in n.targets):
            return None
    out = []
    for n in tree.body:
        if isinstance(n, ast.FunctionDef) and not n.name.startswith('_'):
            out.append((_sig(n), _first_line(n)))
        elif isinstance(n, ast.ClassDef) and not n.name.startswith('_'):
            out.append((n.name, _first_line(n)))
            for m in n.body:
                if isinstance(m, ast.FunctionDef) and not m.name.startswith('_'):
                    out.append((f'{n.name}.{_sig(m, True)}', _first_line(m)))
    return out


def files(root=ROOT):
    """the kit's modules first, then every other Python file of the repo"""
    found = []
    for d, dirs, names in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not x.startswith('.'))
        found += [os.path.join(d, n) for n in sorted(names) if n.endswith('.py') and n not in SKIP_FILES]
    kit = os.path.join(root, 'motionkit') + os.sep
    return sorted(found, key=lambda p: (not p.startswith(kit), p))


def main():
    ap = argparse.ArgumentParser(description='what the kit can already draw and do')
    ap.add_argument('words', nargs='*', help='show only what matches every one of these words')
    ap.add_argument('--missing', action='store_true', help='list public functions without a description')
    ap.add_argument('--no-films', action='store_true', help='leave out films/, which git ignores and stays on your computer')
    a = ap.parse_args()
    words = [w.lower() for w in a.words]
    n = bare = 0
    films = os.path.join(ROOT, 'films') + os.sep
    for p in files():
        if a.no_films and p.startswith(films):
            continue
        es = entries(p)
        if not es:
            continue
        rel = os.path.relpath(p, ROOT)
        rows = [(s, d) for s, d in es
                if all(w in f'{rel} {s} {d}'.lower() for w in words) and not (a.missing and d)]
        bare += sum(1 for s, d in es if not d)
        if not rows:
            continue
        print(f'\n{rel}')
        for s, d in rows:
            n += 1
            s = s if len(s) <= 46 else s[:43] + '...'
            print(f'  {s:46s}  {d}' if d else f'  {s}')
    if a.missing:
        print(f'\n{n} without a description.' + (' Give each a one-line docstring: the next session finds it by that line.' if n else ''))
        return 1 if n else 0
    else:
        print(f'\n{n} entries' + (f', {bare} without a description (--missing lists them)' if bare else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
