"""The pace report: where a finished film goes quiet. Lists every stretch longer than GAP seconds in which nothing
lands: no cut, no seam, no camera punch, shake or cut, no sound cue, no lyric line arriving, and no sudden change
measured in the picture. The motion check (`render --check`) asks that something moves; this asks that something
happens (docs/CRAFT.md, section 5: an effect every one to two seconds, each with a reason).

    python -m motionkit.pace films/<slug>/film.py               # the report; exits 1 on a quiet stretch
    python -m motionkit.pace films/<slug>/film.py --list        # also every event found, with its time

A stretch that is meant to be quiet (a deadpan pause, the last chord) goes in the film's HOLDS or QUIET list,
[(t0, t1, 'why')], like the motion check's holds. The film's lyric blocks are read from `LYR` when it has one.
"""
import argparse, sys
import numpy as np
from . import render

GAP = 5.0           # seconds: the longest stretch with nothing landing. CRAFT asks for a hit every 1 to 2 s, but
                    # eased hits inside a shot are not all measured: the film CRAFT was learned from peaks at 4.5 s
STEP = 0.1          # seconds between the small frames that measure the picture
SCALE = 0.125       # size of those frames
SPIKE = 2.5         # a measured event changes this many times more of the screen than the second around it
SPIKE_MIN = 0.12    # ... and at least this share of the screen's cells


def declared(m):
    """the events a film declares: [(t, what)]"""
    ev = [(s[0], 'cut') for s in m.SHOTS[1:]]
    ev += [(x[2], f'seam {x[3].kind}') for x in getattr(m, '_seams', [])]
    cam = getattr(m, 'CAM', None)
    if cam is not None:
        ev += [(p[0], 'punch') for p in cam.punches] + [(s[0], 'shake') for s in cam.shakes]
        ev += [(c, 'camera cut') for c in cam.cuts]
        ev += [(k[0], 'camera move') for k in cam.keys[1:]]
    ev += [(c[0], f'sound {c[1]}') for c in (getattr(m, 'CUES', None) or [])]
    for b in getattr(m, 'LYR', None) or []:
        if hasattr(b, 't0'):
            ev.append((b.t0, 'lyric line'))
    return [(float(t), w) for t, w in ev if 0 <= t <= m.DUR]


def measured(m, step=STEP, scale=SCALE):
    """events seen in the picture: a frame that changes much more of the screen than the frames around it"""
    times = np.arange(0, m.DUR, step)
    share, prev = [], None
    for t in times:
        fr = render.frame(float(t), scale, finish=False)
        share.append(render._moving(prev, fr, gh=9, gw=16, thr=24) if prev is not None else 0.0)
        prev = fr
    share = np.array(share)
    k = max(1, int(round(1.0 / step)))
    out = []
    for i in range(1, len(share)):
        around = np.concatenate([share[max(0, i - k):i - 1], share[i + 2:i + k + 1]])
        base = float(np.median(around)) if len(around) else 0.0
        if share[i] >= SPIKE_MIN and share[i] >= SPIKE * max(base, 0.02):
            out.append((float(times[i]), f'picture change {share[i]:.0%}'))
    return out


def quiet(m, events, gap=GAP):
    """the stretches longer than gap with no event, outside HOLDS and QUIET: [(t0, t1)]"""
    ok = [(h[0], h[1]) for h in (getattr(m, 'HOLDS', None) or []) + (getattr(m, 'QUIET', None) or [])]
    ts = sorted({0.0, m.DUR} | {round(t, 3) for t, _ in events})
    bad = []
    for a, b in zip(ts, ts[1:]):
        if b - a > gap + 1e-6 and not any(h0 <= a + 0.5 and b <= h1 + 0.5 for h0, h1 in ok):
            bad.append((a, b))
    return bad


def main():
    """the command line: print the pace report and exit 1 on a quiet stretch"""
    ap = argparse.ArgumentParser(description='where a finished film goes quiet (docs/CRAFT.md, section 5)')
    ap.add_argument('film')
    ap.add_argument('--gap', type=float, default=GAP, help=f'seconds with nothing landing that count as quiet ({GAP})')
    ap.add_argument('--list', action='store_true', help='print every event found')
    a = ap.parse_args()
    m = render.load(a.film)
    ev = sorted(declared(m) + measured(m))
    if a.list:
        for t, w in ev:
            print(f'  {t:7.2f}s  {w}')
    bad = quiet(m, ev, a.gap)
    if bad:
        print('PACE REPORT')
        for t0, t1 in bad:
            print(f'  {t0:7.2f}s to {t1:.2f}s ({t1 - t0:.1f} s): nothing lands. Add a hit with a reason (a punch, a '
                  f'ding, a stamp, a counter tick, a new framing), or list it in QUIET with why')
    n = len({round(t, 1) for t, _ in ev})
    print(f'pace: {len(bad)} quiet stretch{"" if len(bad) == 1 else "es"}; {n} events in {m.DUR:.1f} s, '
          f'one every {m.DUR / max(1, n):.1f} s')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
