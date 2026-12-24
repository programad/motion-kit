"""Run every check of the kit with one command. It says what passed, what failed and how long each took.

    python tools/check_all.py                    # everything, one check after another
    python tools/check_all.py --quick            # only the checks that take seconds
    python tools/check_all.py --only tests,beats # these checks
    python tools/check_all.py --list             # the names, and the command behind each

It needs only what the Quick start in README.md installs, draws into a temporary folder and changes nothing in the
repo. Exit code 1 when a check fails; its last lines are printed. A film has its own check:
`python -m motionkit.render film.py --check`.
"""
import argparse, os, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# (name, arguments after python, quick); OUT is a temporary folder
CHECKS = [
    ('history', ['tools/check_history.py'], True),
    ('tests', ['-m', 'unittest', 'discover', 'tests'], True),
    ('catalog', ['-m', 'motionkit.catalog', '--missing', '--no-films'], True),
    ('beats', ['-m', 'motionkit.beats', '--check'], True),
    ('craft', ['-m', 'motionkit.craft', '--selftest'], True),
    ('steady', ['-m', 'motionkit.steady', '--selftest'], True),
    ('timeline', ['-m', 'motionkit.timeline'], True),
    ('turn', ['-m', 'motionkit.turn'], True),
    ('rig', ['-m', 'motionkit.rig'], True),
    ('lips', ['-m', 'motionkit.lips'], True),
    ('speech', ['-m', 'motionkit.speech'], True),
    ('puppet', ['-m', 'motionkit.puppet'], True),
    ('drawn', ['-m', 'motionkit.drawn'], True),
    ('character', ['-m', 'motionkit.character'], True),
    ('presets', ['-m', 'motionkit.presets'], True),
    ('mascot_test', ['-m', 'motionkit.mascot_test'], True),
    ('film', ['-m', 'motionkit.render', 'examples/blank/film.py', '--check'], True),
    ('template', ['-m', 'motionkit.batch', 'examples/thank-you/film.py', 'examples/thank-you/extremes.csv', '--check'], True),
    ('moves', ['-m', 'motionkit.moves'], False),
    ('kinetic', ['-m', 'motionkit.kinetic'], False),
    ('vfx', ['-m', 'motionkit.vfx'], False),
    ('lines', ['-m', 'motionkit.lines'], False),
    ('comic', ['-m', 'motionkit.comic'], False),
    ('neon', ['-m', 'motionkit.neon'], False),
    ('manners', ['-m', 'motionkit.manners', '--check'], False),
    ('transitions', ['-m', 'motionkit.transitions', '--check'], False),
    ('transit', ['-m', 'motionkit.transit', '--check'], True),
    ('drafting', ['-m', 'motionkit.drafting', '--check'], False),
    ('widgets', ['-m', 'motionkit.widgets', '--check'], False),
    ('props', ['-m', 'motionkit.props', '--check'], False),
    ('vehicles', ['-m', 'motionkit.vehicles', '--check'], False),
    ('workdesk', ['-m', 'motionkit.workdesk', '--check'], False),
    ('daynight', ['-m', 'motionkit.daynight'], True),
    ('light', ['-m', 'motionkit.light', '--no-time'], False),
    ('liquid', ['-m', 'motionkit.liquid', '--no-time'], False),
    ('cloth', ['-m', 'motionkit.cloth'], False),
    ('animals', ['-m', 'motionkit.animals', 'OUT/animals.png'], False),
    ('styles', ['-m', 'motionkit.styles', '--check'], False),
    ('styled', ['-m', 'motionkit.styled', '--check-only'], False),
    ('scenes', ['-m', 'motionkit.scenes', '--check'], False),
    ('framing', ['-m', 'motionkit.framing'], False),
    ('figure', ['-m', 'motionkit.figure', 'OUT/figures.png'], False),
    ('mascots', ['-m', 'motionkit.mascots', 'OUT/mascots.png'], False),
    ('robots', ['-m', 'motionkit.robots', 'OUT/robots.png'], False),
    ('together', ['-m', 'motionkit.together', 'OUT/together.png'], False),
    ('critters', ['examples/mascot-lab/critters.py', '--check'], False),
]

NEEDS = {'lips': 'espeak-ng'}                # programs a check needs that the kit itself does not


def setup():
    """what is missing on this computer, each with the way to get it"""
    bad = []
    if sys.version_info < (3, 10):
        bad.append(f'Python 3.10 or newer is needed; this is {sys.version.split()[0]}')
    for name in ('cairo', 'numpy', 'fontTools', 'shapely'):
        try:
            __import__(name)
        except ImportError as e:
            bad.append(f'{name} cannot be used ({e}): turn on the virtual environment, then  pip install -r requirements.txt')
    if not shutil.which('ffmpeg'):
        bad.append('ffmpeg is missing: see Quick start in README.md')
    return bad


def run(args, out):
    """(passed, seconds, everything it printed) of one check"""
    t = time.time()
    cmd = [sys.executable] + [a.replace('OUT', out) for a in args]
    r = subprocess.run(cmd, cwd=ROOT, text=True, errors='replace', stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return r.returncode == 0, time.time() - t, r.stdout


def main():
    """the command line: run the chosen checks and report"""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--quick', action='store_true', help='only the checks that take seconds')
    ap.add_argument('--only', help='these checks, by name, with commas between')
    ap.add_argument('--list', action='store_true', help='list the checks and stop')
    a = ap.parse_args()
    names = [n for n, _, _ in CHECKS]
    only = [n.strip() for n in a.only.split(',')] if a.only else None
    if only and set(only) - set(names):
        ap.error('no such check: %s. There are: %s' % (', '.join(sorted(set(only) - set(names))), ', '.join(names)))
    todo = [c for c in CHECKS if (c[0] in only if only else c[2] or not a.quick)]
    if a.list:
        for name, args, quick in todo:
            print(f'{name:12} {"quick" if quick else "slow ":5}  python {" ".join(args)}')
        return 0
    missing = setup()
    if missing:
        print('SET-UP\n  ' + '\n  '.join(missing))
        return 1
    failed, skipped, start = [], [], time.time()
    with tempfile.TemporaryDirectory() as out:
        for name, args, _ in todo:
            print(f'{name:12} ', end='', flush=True)
            if name in NEEDS and not shutil.which(NEEDS[name]):
                skipped.append(name)
                print(f'skip  needs {NEEDS[name]}, which is optional')
                continue
            good, secs, text = run(args, out)
            print(f'{"pass" if good else "FAIL"}  {secs:6.1f} s', flush=True)
            if not good:
                failed.append(name)
                print('    ' + '\n    '.join(text.rstrip().splitlines()[-25:]))
    ran = len(todo) - len(skipped)
    print(f'\n{ran - len(failed)} of {ran} checks pass, {time.time() - start:.0f} s'
          + (f'. Skipped: {", ".join(skipped)}' if skipped else '')
          + (f'. Failed: {", ".join(failed)}' if failed else ''))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
