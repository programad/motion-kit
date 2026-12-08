"""The looks the kit can make: one folder per style under styles/, described by its style.md.

    python -m motionkit.styles              # every style: name, status, what it is good for
    python -m motionkit.styles neon         # only the styles that mention every word given

A style is "ready" when the kit draws it today, and a "recipe" when its first film still has to build the
drawing manner and the finish. See styles/README.md to add one.
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, 'styles')


def read(path):
    """(fields, body) of a style.md: the key: value lines between the --- markers, then the text"""
    with open(path) as f:
        text = f.read()
    fields, body = {}, text
    if text.startswith('---'):
        head, _, body = text[3:].partition('\n---')
        for ln in head.strip().splitlines():
            k, _, v = ln.partition(':')
            if k.strip():
                fields[k.strip()] = v.strip()
    return fields, body.strip()


def all_styles():
    """[(slug, fields, body)] of every style, ready ones first"""
    out = []
    for slug in sorted(os.listdir(DIR)):
        p = os.path.join(DIR, slug, 'style.md')
        if os.path.exists(p):
            f, b = read(p)
            out.append((slug, f, b))
    return sorted(out, key=lambda s: (s[1].get('status') != 'ready', s[0]))


def main():
    """print the styles that mention every word given on the command line"""
    words = [w.lower() for w in sys.argv[1:]]
    rows = [(s, f, b) for s, f, b in all_styles() if all(w in f'{s} {f} {b}'.lower() for w in words)]
    for slug, f, _ in rows:
        print(f"{slug:18s} {f.get('status', '?'):7s} {f.get('good_for', '')}")
        if f.get('status') == 'ready':
            print(f"{'':26s} example {f.get('example')}, preview {f.get('preview')}")
    print(f"\n{len(rows)} style{'' if len(rows) == 1 else 's'}. Details: styles/<name>/style.md")
    return 0


if __name__ == '__main__':
    sys.exit(main())
