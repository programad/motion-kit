"""Motion Kit: motion-graphics films drawn in code (README.md)."""


def _help():
    """`python -m motionkit.<tool> --help`: many tools take only file names and have no option parser, and used to draw
    their sheets into files called --help.png. For those, print what the tool says about itself and stop"""
    import ast, importlib.util, sys
    args = getattr(sys, 'orig_argv', [])
    if sys.argv[:1] != ['-m'] or not {'--help', '-h'} & set(sys.argv[1:]) or '-m' not in args[:-1]:
        return
    name = args[args.index('-m') + 1]
    spec = importlib.util.find_spec(name) if name.startswith('motionkit.') else None
    if spec and spec.origin:
        with open(spec.origin, encoding='utf-8') as f:
            src = f.read()
        if 'argparse' not in src:
            print(ast.get_docstring(ast.parse(src)) or name)
            raise SystemExit(0)


_help()
