"""The standard test of a mascot: one routine that every character built on `motionkit.character` must get through
(every side, the standard poses turned both ways, every named expression, talking while it looks round and nods,
covering ground, hard bends), checked frame by frame. A fault found here is fixed in the kit (`drawn`, `character`,
`presets`), not in the mascot.

    python -m motionkit.mascot_test examples/mascot-lab/zoo.py            # every mascot of a cast file (CAST, PAL)
    python -m motionkit.mascot_test examples/mascot-lab/crew.py --only mimi,bibi --sheet out/test
"""
import argparse
import importlib.util
import math
import os
import sys

import numpy as np

from . import character, drawn
from .rig import smooth

FPS = 30
POP_R, POP_AREA, FAST_AREA = 3, 12, 260       # as the lab's pop check: quarter-size blobs
PHASES = (('stand', 0.0), ('turn round', 0.5), ('poses', 5.0), ('expressions', 10.4), ('talk and look', 15.6), ('travel', 18.2),
          ('bends', 21.2), ('end', 23.4))


def _pulse(t, t0, t1, fade=0.35):
    return smooth(min(max((t - t0) / fade, 0.0), 1.0)) * (1.0 - smooth(min(max((t - t1) / fade, 0.0), 1.0)))


def routine(ch):
    """the standard routine of a character: (seconds, pose function of time)"""
    P = character.standard_poses(ch)
    order = ['rest', 'happy', 'wave', 'lean', 'sing', 'oops', 'rest']
    plan = [(4.9 + 0.78 * i, P[n]) for i, n in enumerate(order)]
    ex = list(character.EXPRESSIONS)
    plan += [(10.4 + 0.4 * i, drawn.blend(ch.rest, character.express(ch, e), 1.0)) for i, e in enumerate(ex)]
    plan += [(15.3, ch.rest)]
    plan = [(0.0, ch.rest)] + plan
    base = ch.rest.get('yaw', 0.0)
    roller = ch.kind == 'roller'

    def pose(t):
        p = dict(drawn.act(plan, t, 0.78 if t < 10.4 else 0.5))
        u = min(max((t - 0.5) / 4.3, 0.0), 1.0)
        yaw = base + 360.0 * (u * u * (3 - 2 * u))
        yaw += 26.0 * math.sin((t - 5.0) * 1.3) * _pulse(t, 5.0, 10.2)                # the poses, turned both ways
        yaw += 14.0 * math.sin((t - 10.4) * 1.1) * _pulse(t, 10.4, 15.2)
        w = _pulse(t, 15.6, 18.0)                                                    # talk, look round, nod
        if w:
            s = t - 15.6
            keys = dict(p.get('keys', {}))
            keys.update(open=w * (0.5 + 0.5 * math.sin(s * 14.0)) * 0.9, round=w * max(math.sin(s * 3.1), 0.0), wide=w * max(-math.sin(s * 3.1), 0.0))
            p['keys'] = keys
            p['turn'] = w * math.sin(s * 2.7)
            p['nod'] = w * math.sin(s * 4.1) * 0.8
        w = _pulse(t, 18.2, 21.0, 0.5)                                               # cover ground
        if w:
            d = 150.0 * (t - 18.2)
            p = drawn.blend(p, character.travel(ch, d), w)
            yaw += ((90.0 - base) if roller else 70.0) * w
        w = _pulse(t, 21.2, 23.0)                                                    # hard bends
        if w:
            s = math.sin((t - 21.2) * 3.4)
            b = dict(p.get('body', {}))
            b.update(bend=b.get('bend', 0.0) + 20.0 * s * w, rot=b.get('rot', 0.0) + 5.0 * s * w, sy=b.get('sy', 1.0) * (1.0 - 0.07 * w * abs(s)))
            p['body'] = b
        p['yaw'] = yaw
        return p
    return PHASES[-1][1], pose


def _phase(t):
    return [n for n, t0 in PHASES if t >= t0][-1]


def test(ch, pal, pops=True):
    """every fault of a character in the standard routine, as plain sentences (empty when it passes)"""
    import cairo
    from .rig import CairoCanvas
    A = ch.art
    out = list(character.audit(ch))
    m = ch.measure()
    Hh, Ww = m['height'], m['width']
    dur, fn = routine(ch)
    actor = ch.actor(fn, blinks=False)

    def seen(name, pose):
        W = A.solve(pose)
        return A._seen(A.names[name], pose, W)

    # ---- what must be true standing still
    rest = ch.actor(lambda t: ch.rest, blinks=False).pose(1.0)
    front = dict(rest, yaw=0.0)
    back = dict(rest, yaw=180.0)
    for nm in ('white_l', 'white_r', 'mouth'):
        if nm in A.names:
            if seen(nm, front)[1] < 0.99:
                out.append(f'{ch.name}: {nm} is not fully seen from the front')
            if seen(nm, back)[1] > 0.05:
                out.append(f'{ch.name}: {nm} is seen from behind')
    arms = [l for l in A.limbs.values() if l.get('on') and not l.get('ghost')]
    if len(arms) == 2:                                             # the far arm is BEHIND the body: never both arms on the lens side
        for yw in (0.0, 180.0):
            if min(A._near(l, dict(rest, yaw=yw)) for l in arms) < 0.99:
                out.append(f'{ch.name}: an arm is missing at yaw {yw:.0f} (front and back show two arms)')
        for yw in (60.0, 90.0, 120.0, 240.0, 270.0, 300.0):
            nr = sorted(A._near(l, dict(rest, yaw=yw)) for l in arms)
            if nr[0] > 0.01:
                out.append(f'{ch.name}: at yaw {yw:.0f} the arm of the far side is drawn on the lens side of the body')
            if nr[1] < 0.99:
                out.append(f'{ch.name}: at yaw {yw:.0f} the arm of the near side is hidden')
    for sg, yws in (('tusk_l', (240.0, 270.0, 300.0)), ('tusk_r', (60.0, 90.0, 120.0))):   # tusks stay on through the turn
        for yw in yws:
            if sg in A.names and max(seen('tusk_l', dict(rest, yaw=yw))[1], seen('tusk_r', dict(rest, yaw=yw))[1]) < 0.5:
                out.append(f'{ch.name}: no tusk is seen at yaw {yw:.0f}')
    if 'mouth' in A.names and 'head' in A.names and ch.kind != 'roller':   # the mouth turns WITH the head: it never keeps facing the lens
        wide = lambda q: float(q[:, 0].max() - q[:, 0].min())
        m0 = seen('mouth', front)[0].pts
        side = dict(rest, yaw=90.0)
        m9, h9 = seen('mouth', side)[0].pts, seen('head', side)[0].pts
        deep = (A._on('muzzle') or {}).get('deep', 0.0)            # a very long beak has a long mouth line from the side: its limit grows with it
        if wide(m9) > 0.62 * max(1.0, deep) * wide(m0):
            out.append(f'{ch.name}: in profile the mouth is still drawn from the front ({wide(m9) / max(wide(m0), 1e-6):.0%} of its width)')
        on_m = A._on(A.names['mouth']['part'], A.names['mouth'])
        if on_m and on_m.get('forms') and wide(m9) < 0.06 * wide(m0):
            out.append(f'{ch.name}: in profile the mouth has no side left on the snout')
        ws = [wide(seen('mouth', dict(rest, yaw=float(y)))[0].pts) for y in range(0, 91, 10)]
        if any(b > a_ * 1.04 + 0.5 for a_, b in zip(ws, ws[1:])):
            out.append(f'{ch.name}: the mouth grows wider while the head turns away')
        if m9[:, 0].mean() < h9[:, 0].mean() + 0.2 * (h9[:, 0].max() - h9[:, 0].mean()):
            out.append(f'{ch.name}: in profile the mouth is not on the side the head faces')
        long_ = bool(on_m) and on_m.get('deep', 0.0) > 0.7       # a long beak's near side is truly seen for longer
        away = dict(rest, yaw=165.0 if long_ else 140.0)
        al = seen('mouth', away)[1]
        on = A._on(A.names['mouth']['part'], A.names['mouth'])
        if on and on.get('scale') == 'round':                    # on a snout, what its own turn leaves is painted beside the head
            al = max(al, A._wa)
        if al > 0.05:
            out.append(f'{ch.name}: the mouth is still seen when the head has turned {165 if long_ else 140} degrees away')
    if 'head' in A.names and 'white_l' in A.names:
        hp = seen('head', front)[0].pts
        for nm in ('white_l', 'white_r'):
            q = seen(nm, front)[0].pts
            cx_, cy_ = q[:, 0].mean(), q[:, 1].mean()
            if not (hp[:, 0].min() < cx_ < hp[:, 0].max() and hp[:, 1].min() < cy_ < hp[:, 1].max()):
                out.append(f'{ch.name}: {nm} is not on the head')
    for yaw in range(0, 360, 30):                                # feet on the floor, from every side
        pose = dict(rest, yaw=float(yaw))
        W = A.solve(pose)
        low = -1e9
        for it in A.items:
            if it['kind'] == 'shape' and it['part'] != 'shadow' and not it.get('tag'):
                s, al = A._seen(it, pose, W)
                if al > 0.5:
                    low = max(low, float(s.pts[:, 1].max()))
        hov = getattr(ch, 'hover', 0.0)                             # a flyer stays in the air, over its shadow
        if not ((-1.2 * hov < low < -0.15 * hov) if hov else (-0.03 * Hh < low < 0.04 * Hh)):
            out.append(f'{ch.name}: at yaw {yaw} the lowest point is {low:.0f} px from the floor')
            break

    # ---- every frame of the routine: finite numbers, nothing flung away, nothing that pops
    sc = min(140.0 / Hh, 200.0 / max(Ww, 1.0))                   # the size a mascot has in a quarter-size frame of a film
    cw_, chh = 320, 200

    def shot(t, k=1):
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, cw_ * k, chh * k)
        ctx = cairo.Context(surf)
        ctx.set_source_rgb(*pal['bg'][:3])
        ctx.paint()
        cv = CairoCanvas(ctx, pal)
        cv.show_guides = False
        actor.draw(cv, t, cw_ * k / 2, (chh - 14) * k, sc * k)
        return np.frombuffer(surf.get_data(), np.uint8).reshape(chh * k, -1, 4)[:, :, :3].astype(np.int16)

    def blob(a, b, r=POP_R):
        chg = np.abs(a - b).max(axis=2) > 40
        er = chg.copy()
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                er &= np.roll(np.roll(chg, dy, 0), dx, 1)
        return int(er.sum())

    def really(t):
        """a small blob looked at again at twice the size: a quick blink of a big eye is a move, not a pop"""
        a2, m2, b2 = shot(t - 1.0 / FPS, 2), shot(t - 0.5 / FPS, 2), shot(t, 2)
        n2 = blob(b2, a2, 2 * POP_R)
        return n2 > 4 * POP_AREA and max(blob(m2, a2, 2 * POP_R), blob(b2, m2, 2 * POP_R)) > 0.7 * n2
    prev, flung, popped = None, set(), {}
    bg = np.array(shot(0.0)[0, 0])
    fast = max(FAST_AREA, 0.06 * int((np.abs(shot(0.0) - bg).max(axis=2) > 8).sum()))   # a big mascot sweeps a big area
    for i in range(int(dur * FPS)):
        t = i / FPS
        pose = actor.pose(t)
        W = A.solve(pose)
        for it in A.items:
            if it['kind'] != 'shape':
                continue
            s, al = A._seen(it, pose, W)
            if not np.isfinite(s.pts).all():
                out.append(f'{ch.name}: a shape of {it["part"]!r} is not a number at {t:.2f} s ({_phase(t)})')
                return out
            if al > 0.05 and (np.abs(s.pts[:, 0]).max() > 2.2 * max(Ww, Hh) or s.pts[:, 1].max() > 0.2 * Hh or s.pts[:, 1].min() < -2.0 * Hh):
                flung.add((it['part'], _phase(t)))
        if pops:
            a = shot(t)
            if prev is not None:
                n = blob(a, prev)
                if n > POP_AREA:
                    mid = shot(t - 0.5 / FPS)
                    half = max(blob(mid, prev), blob(a, mid))
                    if (half > 0.7 * n and (n > 2 * POP_AREA or really(t))) or n > fast:
                        ph = _phase(t)
                        if ph not in popped or n > popped[ph][0]:
                            popped[ph] = (n, t, half <= 0.7 * n)
            prev = a
    for part, ph in sorted(flung):
        out.append(f'{ch.name}: part {part!r} leaves the character during {ph!r}')
    for ph, (n, t, fast) in popped.items():
        out.append(f'{ch.name}: {"too fast to read" if fast else "a pop"} during {ph!r} at {t:.2f} s (a blob of {n} changes in one frame)')
    return out


def sheet(ch, pal, path, n=12):
    """twelve stills of the routine on one wide PNG, to look at"""
    import cairo
    from .rig import CairoCanvas
    dur, fn = routine(ch)
    actor = ch.actor(fn, blinks=False)
    m = ch.measure()
    sc = min(200.0 / m['height'], 230.0 / max(m['width'], 1.0))
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, 240 * n, 280)
    ctx = cairo.Context(surf)
    ctx.set_source_rgb(*pal['bg'][:3])
    ctx.paint()
    cv = CairoCanvas(ctx, pal)
    for i in range(n):
        t = 0.3 + (dur - 0.6) * i / (n - 1)
        actor.draw(cv, t, 120 + 240 * i, 262, sc)
        cv.text(f'{_phase(t)} {t:.1f}s', 8 + 240 * i, 18, 13, 'muted', 'l')
    surf.write_to_png(path)


def _one(args):
    path, name, pops = args
    mod = _load(path)
    return name, test(mod.CAST[name], mod.PAL, pops)


def _load(path):
    spec = importlib.util.spec_from_file_location('cast_' + os.path.basename(path)[:-3], path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    spec.loader.exec_module(mod)
    return mod


def check():
    """self-test: the test finds a planted fault (a face that shows from behind) and passes a sound build"""
    from . import presets
    pal = dict(paper=(1, 1, 1), ink=(0.17, 0.16, 0.29), accent=(1, 0.77, 0.19), shadow=(0.2, 0.2, 0.3), pupil=(0.15, 0.14, 0.25),
               mouth=(0.4, 0.13, 0.28), tongue=(1, 0.48, 0.6), fur=(0.79, 0.55, 0.35), bg=(1, 0.97, 0.93), muted=(0.6, 0.6, 0.7))
    ch = presets.build(dict(name='sound', colors=dict(skin='fur'), marks='spots', clothes=('scarf',), accessories=('glasses',)), pal)
    assert not test(ch, pal, pops=False), test(ch, pal, pops=False)
    ch.art.parts['eye_l']['on'] = dict(ch.art.parts['eye_l'].get('on') or ch.art._on('eye_l'), mode='outline')
    assert any('seen from behind' in f for f in test(ch, pal, pops=False))
    print('mascot_test: all checks pass')


def main():
    """the command line: test every mascot of a cast file"""
    ap = argparse.ArgumentParser()
    ap.add_argument('cast', nargs='?')
    ap.add_argument('--only')
    ap.add_argument('--sheet')
    ap.add_argument('--no-pops', action='store_true')
    ap.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 2) - 1))
    a = ap.parse_args()
    if not a.cast:
        return check()
    mod = _load(a.cast)
    names = a.only.split(',') if a.only else list(mod.CAST)
    if a.sheet:
        os.makedirs(a.sheet, exist_ok=True)
        for n in names:
            sheet(mod.CAST[n], mod.PAL, os.path.join(a.sheet, f'{n}.png'))
    jobs = [(a.cast, n, not a.no_pops) for n in names]
    if a.jobs > 1 and len(jobs) > 1:
        from multiprocessing import Pool
        with Pool(a.jobs) as pool:
            res = pool.map(_one, jobs)
    else:
        res = [_one(j) for j in jobs]
    bad = 0
    for n, faults in res:
        bad += len(faults)
        print(f'{n}: ' + ('pass' if not faults else ''))
        for f in faults:
            print('  ' + f)
    print(f'mascot test: {len(res) - sum(1 for _, f in res if f)} of {len(res)} pass')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
