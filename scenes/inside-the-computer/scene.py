"""Inside the computer: a circuit board seen from straight above, a landscape of chips, traces and packets of data.

Packets run down the lanes into a switch (the junction) and out of it to the big chip and off the board; a fan turns
over one corner. The film writes on `chip` (the big chip's blank plate) and `memory` (a small chip's), points at
`junction`, and sends its own packet down the free lane in the middle of the main bus: `lane(u)` gives the point and
the heading at u (0 where the lane comes into the picture, 1 at the big chip's pin; `lane_stop` is the u where a
packet waits at the junction) and `packet(ctx, x, y, ang, col)` draws one in the scene's manner. dial 0: a calm
flow, a packet now and then, the traces in the ok tone. dial 1: a jam: packets bumper to bumper on every lane into
the junction, creeping in stops and starts, the lanes and the junction's light in the alarm tone, almost nothing
coming out. Anchors: junction, chip (box), memory (box), lane_in, lane_out, lane_stop (a number), packet (a packet's
length). Options: packets=False (the board alone), clearing=True (while a film eases the dial back down: the queue
drains forward). The dial moves no clock, only where the queue ends, so the film may ease it at any second of the
shot; ease it up over six seconds or more, or the packets rush to fill the queue. `flow(t, dial)` lists every packet
drawn, `problems()` checks that none runs backwards, jumps or overlaps, and `selftest()` checks that check.
"""
import math
from motionkit import core as C, look
from motionkit.scenes import tone, fit, landscape, glow, come, pieces

STANDINS = {}
COLS = ('paper', 'accent', 'soft', 'primary', 'paper', 'accent', 'soft')
SPEED, GAP, QGAP = 5.5, 6.0, 1.82          # in lane widths: a free packet's speed a second, the gap between packets in a calm flow and in a queue
SOFT = 0.3                                 # seconds a packet takes to slow into a queue


# ---------- lines on the board ----------
def _cum(pts):
    """the length along a line at each of its points"""
    out = [0.0]
    for a, b in zip(pts, pts[1:]):
        out.append(out[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return out


def _at(pts, s):
    """the point s along a line and the heading there: (x, y, angle); beyond its ends it runs straight on"""
    cum = _cum(pts)
    i = 0
    while i < len(pts) - 2 and s > cum[i + 1]:
        i += 1
    (x0, y0), (x1, y1) = pts[i], pts[i + 1]
    L = (cum[i + 1] - cum[i]) or 1.0
    f = (s - cum[i]) / L
    return x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, math.atan2(y1 - y0, x1 - x0)


def _ride(pts, s, half):
    """a packet s along a line, as long as 2 * half: (x, y, angle) with its nose and its tail both on the line, so it
    swings round a corner instead of snapping to the new heading"""
    (ax, ay, _), (bx, by, _) = _at(pts, s - half), _at(pts, s + half)
    return (ax + bx) / 2, (ay + by) / 2, math.atan2(by - ay, bx - ax)


def _sub(pts, s0, s1):
    """the part of a line between s0 and s1 along it"""
    cum = _cum(pts)
    s0, s1 = max(s0, 0.0), min(s1, cum[-1])
    if s1 <= s0:
        return []
    return [_at(pts, s0)[:2]] + [p for p, c in zip(pts, cum) if s0 < c < s1] + [_at(pts, s1)[:2]]


def _offset(pts, d):
    """the line moved d to the right of its direction, its corners mitred: a parallel trace"""
    out = []
    for i, (x, y) in enumerate(pts):
        ns = []
        for a, b in ((i - 1, i), (i, i + 1)):
            if a >= 0 and b < len(pts):
                dx, dy = pts[b][0] - pts[a][0], pts[b][1] - pts[a][1]
                L = math.hypot(dx, dy) or 1.0
                ns.append((-dy / L, dx / L))
        nx, ny = sum(v[0] for v in ns) / len(ns), sum(v[1] for v in ns) / len(ns)
        k = d / max(nx * nx + ny * ny, 0.3)
        out.append((x + nx * k, y + ny * k))
    return out


def _dog(a, b, first='h', f=0.4):
    """a trace from a to b the way a board routes it: straight, a 45 degree stretch, straight; `first` = 'h' or 'v', the way it leaves a"""
    (x0, y0), (x1, y1) = a, b
    if first == 'h':
        dd = math.copysign(abs(y1 - y0), x1 - x0)
        xa = x0 + (x1 - x0 - dd) * f
        return [(x0, y0), (xa, y0), (xa + dd, y1), (x1, y1)]
    dd = math.copysign(abs(x1 - x0), y1 - y0)
    ya = y0 + (y1 - y0 - dd) * f
    return [(x0, y0), (x0, ya), (x1, ya + dd), (x1, y1)]


def _board():
    """the board for this screen size: the junction, the chips, every lane (its line and what runs on it)"""
    W, H = C.W, C.H
    p = min(W, H) * 0.028                                   # a lane's width: everything is sized from it
    jh = p * 2.7                                            # half the junction's side
    if landscape():
        J = (W * 0.40, H * 0.55)
        cs = H * 0.34
        cpu = (W * 0.735 - cs / 2, H * 0.44 - cs / 2, cs, cs)
        mem = [(W * x - p * 2.4, H * 0.145 - p * 2.6, p * 4.8, p * 5.2) for x in (0.215, 0.307, 0.40)]
        main_in = [(0.0, J[1]), (J[0] - jh, J[1])]
        main_out = _dog((J[0] + jh, J[1]), (cpu[0], cpu[1] + cs / 2), 'h', 0.42)
        mx = mem[1][0] + mem[1][2] / 2
        side_in = _dog((mx, mem[1][1] + mem[1][3]), (J[0], J[1] - jh), 'v', 0.3)
        side_out = _dog((J[0], J[1] + jh), (J[0] + p * 5.5, H + p * 4), 'v', 0.3)
        fan = (W * 0.955, H * 0.07, H * 0.15)
        io = (W * 0.085, H * 0.74, p * 6.4, p * 5.2)
        caps = [(W * (0.6 + 0.052 * i), H * 0.875) for i in range(4)]
    else:
        J = (W * 0.5, H * 0.6)
        cs = W * 0.4
        cpu = (W * 0.56 - cs / 2, H * 0.255 - cs / 2, cs, cs)
        mem = [(W * 0.15 - p * 2.6, H * y - p * 2.4, p * 5.2, p * 4.8) for y in (0.44, 0.535, 0.63)]
        main_in = [(J[0], float(H)), (J[0], J[1] + jh)]
        main_out = _dog((J[0], J[1] - jh), (cpu[0] + cs / 2, cpu[1] + cs), 'v', 0.42)
        my = mem[1][1] + mem[1][3] / 2
        side_in = _dog((mem[1][0] + mem[1][2], my), (J[0] - jh, J[1]), 'h', 0.3)
        side_out = _dog((J[0] + jh, J[1]), (W + p * 4, J[1] + p * 5.5), 'h', 0.3)
        fan = (W * 0.9, H * 0.94, W * 0.2)
        io = (W * 0.1, H * 0.8, p * 5.2, p * 6.4)
        caps = [(W * 0.86, H * (0.42 + 0.042 * i)) for i in range(4)]

    def run(line, far0=0.0, far1=0.0):
        """a line made longer at its start and its end, so packets come from under a chip or from off the screen"""
        a = _at(line, -far0)[:2]
        b = _at(line, _cum(line)[-1] + far1)[:2]
        return [a] + line[1:-1] + [b]
    lanes = []
    for sg, k in ((-1, 0), (1, 1)):
        lanes.append({'pts': run(_offset(main_in, sg * p), p * 5), 'role': 'in', 'ph': 0.13 + 0.5 * k, 'k': k})
        lanes.append({'pts': run(_offset(main_out, sg * p), 0, p * 2), 'role': 'out', 'ph': 0.4 + 0.5 * k, 'k': 2 + k})
        lanes.append({'pts': run(_offset(side_in, sg * p * 0.5), p * 2), 'role': 'in', 'ph': 0.62 + 0.45 * k, 'k': 4 + k})
        lanes.append({'pts': run(_offset(side_out, sg * p * 0.5)), 'role': 'out', 'ph': 0.05 + 0.55 * k, 'k': 6 + k})
    free = main_in + main_out
    return {'p': p, 'jh': jh, 'J': J, 'cpu': cpu, 'mem': mem, 'lanes': lanes, 'free': free, 'fan': fan, 'io': io, 'caps': caps,
            'stop': (_cum(main_in)[-1] - p * 1.1) / _cum(free)[-1], 'main_in': main_in, 'main_out': main_out,
            'side_in': side_in, 'side_out': side_out}


def layout():
    """anchors for this screen size"""
    B = _board()
    p = B['p']
    x, y, w, h = B['cpu']
    mx, my, mw, mh = B['mem'][1]
    return {'junction': B['J'], 'chip': (x + w * 0.2, y + h * 0.3, w * 0.6, h * 0.4), 'memory': (mx + mw * 0.14, my + mh * 0.3, mw * 0.72, mh * 0.4),
            'lane_in': B['free'][0], 'lane_out': B['free'][-1], 'lane_stop': B['stop'], 'packet': p * 1.5, '_': B}


def lane(u):
    """the free lane a film sends its own packet down: (x, y, heading) at u, 0 where it comes into the picture, 1 at the big chip's pin"""
    pts = _board()['free']
    return _ride(pts, u * _cum(pts)[-1], _board()['p'] * 0.75)


def framings():
    """camera keys: wide (the board), medium (the junction and the big chip), close (the junction and its queues), insert (the big chip)"""
    B = _board()
    jx, jy = B['J']
    x, y, w, h = B['cpu']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.45 if landscape() else 1.3, (jx + x + w / 2) / 2, (jy + y + h / 2) / 2),
            'close': fit(2.3, jx - (B['p'] * 2 if landscape() else 0), jy - (0 if landscape() else B['p'])),
            'insert': fit(min(C.W / (w * 1.45), C.H / (h * 1.35)) if landscape() else 1.85, x + w / 2, y + h / 2)}


def packet(ctx, x, y, ang, col='accent', k=1.0):
    """one packet of data from above at (x, y), heading ang: a small block with a lit header, its shadow on the board; col a brand colour name"""
    s = look.S()
    p = _board()['p']
    L, wd = p * 1.5 * k, p * 0.66 * k
    c = tone(col) if isinstance(col, str) else col
    with C.at(ctx, x + p * 0.1, y + p * 0.14, rot=ang):
        C.rect(ctx, -L / 2, -wd / 2, L, wd, C.alpha(s.ink, 0.3), wd * 0.3)
    with C.at(ctx, x, y, rot=ang):
        look.block(ctx, lambda: C.rrect(ctx, -L / 2, -wd / 2, L, wd, wd * 0.3), c, shadow=False)
        C.rect(ctx, L * 0.2, -wd * 0.3, L * 0.18, wd * 0.6, C.alpha(s.ink if col in ('paper',) else s.paper, 0.55), wd * 0.12)
        C.rect(ctx, -L * 0.36, -wd * 0.12, L * 0.42, wd * 0.24, C.alpha(s.ink, 0.16), wd * 0.1)
    C.log_box(ctx, x - L / 2, y - L / 2, L, L, 'packet')


def _queue(dial, length):
    """how far back from the junction the queue reaches on a lane of this length, at this dial"""
    k = C.clamp((C.clamp(dial) - 0.06) / 0.84)
    return length * 1.15 * (0.6 * k + 0.4 * C.smooth(k))


def _sp(x):
    """a soft corner: 0 well below 0, x well above it (a packet takes SOFT seconds to change its speed)"""
    return x if x > SOFT * 30 else SOFT * math.log1p(math.exp(x / SOFT))


def _wave(clock, into, jam, vq):
    """the stop-and-go of a queue: how far a packet lags or leads its even creep; `clock` its own time, `into` how many
    seconds deep it is in the queue (negative before the queue's tail)"""
    tw = GAP / SPEED * 8 / 9                                 # a little off the packets' own beat, so the wave runs down the queue
    inq = 1.0 / (1.0 + math.exp(max(min(-into / SOFT, 30), -30)))
    return 0.7 * jam * inq * vq * tw / C.TAU * math.sin(C.TAU * clock / tw)


def flow(t, dial=0.0, clearing=False):
    """every packet on the board at second t: [(lane, number, distance along the lane, x, y, heading, colour name, how far
    it is there 0..1)]. The dial moves no clock, only where the queue ends, so easing it never runs a packet backwards:
    eased up, more packets pour in and bunch at the junction; a shot that eases it DOWN passes clearing=True, and the
    queue drains through the junction instead of backing away from it."""
    B = _board()
    p = B['p']
    d = C.clamp(dial)
    jam = C.smooth(d)
    v0, vq, tau = SPEED * p, SPEED * p * QGAP / GAP, GAP / SPEED
    out = []
    for ln in B['lanes']:
        pts, ph, k = ln['pts'], ln['ph'], ln['k']
        Lr = _cum(pts)[-1]
        if ln['role'] == 'in':
            q = _queue(d, Lr)
            thq = q / vq
            n_max = int(Lr / (QGAP * p)) + 6
            if not clearing:                                   # counted from the junction: packet i gets there at (i + ph) tau
                i0 = math.ceil((t - p / vq) / tau - ph)        # (on under the lid before it is gone)
                for i in range(i0, i0 + n_max):
                    th = (i + ph) * tau - t
                    sd = Lr - (vq * th + (v0 - vq) * (_sp(th - thq) - _sp(-thq)) - _wave(th, thq - th, jam, vq))
                    if sd < -p * 2:
                        break
                    out.append((k, i, sd) + _ride(pts, sd, p * 0.75) + (COLS[(i * 5 + k * 2) % len(COLS)], 1.0))
            else:                                              # counted from the far end: packet i comes onto the lane at (i + ph) tau
                at = (Lr - q) / v0
                i1 = math.floor(t / tau - ph)
                for i in range(i1, i1 - n_max, -1):
                    age = t - (i + ph) * tau
                    sd = v0 * age - (v0 - vq) * (_sp(age - at) - _sp(-at)) + _wave(age, age - at, jam, vq)
                    if sd > Lr + p:
                        break
                    out.append((k, i, sd) + _ride(pts, sd, p * 0.75) + (COLS[(i * 5 + k * 2) % len(COLS)], 1.0))
        else:                                                  # out of the junction: fewer and fewer get through as it jams
            j1 = math.floor(t / tau - ph)
            for j in range(j1, j1 - int(Lr / (GAP * p)) - 3, -1):
                age = t - (j + ph) * tau
                sd = v0 * (age + 0.25 * (math.exp(-age / 0.25) - 1)) - p       # from under the lid
                if sd > Lr + p * 2:
                    break
                keep = 1.0 if j % 4 == 0 else 1.0 - come(d, (0.42, 0.62, 0.8)[j % 4 - 1])
                if keep > 0.004:
                    out.append((k, j, sd) + _ride(pts, sd, p * 0.75) + (COLS[(j * 5 + k * 3) % len(COLS)], keep))
    return out


def problems(flow_fn=None, quiet=True):
    """what is wrong with the way the packets move, as strings (none when sound): one that runs backwards, two on one lane
    closer than a packet is long, one faster than a free packet while the dial rests, one that backs up while the dial is eased"""
    f = flow_fn or flow
    B = _board()
    p = B['p']
    roles = {ln['k']: ln['role'] for ln in B['lanes']}
    bad = []

    def run(name, dial_at, t0, t1, top=None, **kw):
        """follow every packet frame by frame while the dial does dial_at(t), and note what no packet may do"""
        prev = {}
        for n in range(int((t1 - t0) * 30) + 1):
            t = t0 + n / 30
            now = {(k, i): sd for k, i, sd, *_ in f(t, dial_at(t), **kw)}
            for key, sd in now.items():
                if key in prev:
                    step = sd - prev[key]
                    if step < -0.02 * p:
                        bad.append(f'{name}: packet {key} runs backwards {-step:.1f} px in one frame at {t:.2f} s')
                    elif top and step > top:
                        bad.append(f'{name}: packet {key} moves {step:.1f} px in one frame at {t:.2f} s (a free packet moves {SPEED * p / 30:.1f})')
            lanes = {}
            for (k, i), sd in now.items():
                lanes.setdefault(k, []).append(sd)
            for k, v in lanes.items():
                v.sort()
                gap = min((b - a for a, b in zip(v, v[1:])), default=9e9)
                if roles[k] == 'in' and gap < 1.5 * p:
                    bad.append(f'{name}: two packets on lane {k} are {gap:.1f} px apart at {t:.2f} s, a packet is {1.5 * p:.1f} long')
            prev = now
    for dl in (0.0, 0.35, 0.7, 1.0):
        run(f'dial {dl:g}', lambda t, dl=dl: dl, 20.0, 26.0, top=SPEED * p / 30 * 1.08)
    run('dial eased up', lambda t: C.smooth((t - 200) / 5), 199.0, 206.0)
    run('dial eased down', lambda t: 1 - C.smooth((t - 200) / 5), 199.0, 206.0, clearing=True)
    if not quiet:
        return bad
    seen = set()
    return [b for b in bad if b.split(':')[0] not in seen and not seen.add(b.split(':')[0])]


def selftest():
    """what is wrong with problems() itself (none when sound): it must catch a flow whose clock the dial scales, and a dial eased down without clearing=True"""
    bad = []
    if not problems(lambda t, dial=0.0, clearing=False: flow(t * (1 - 0.8 * dial), 0.0)):
        bad.append('problems() does not catch a flow whose clock the dial scales')
    if not problems(lambda t, dial=0.0, clearing=False: flow(t, dial, False)):
        bad.append('problems() does not catch the dial eased down without clearing=True')
    return bad


def _chip(ctx, box, p, kind='chip', pins=(1, 1, 1, 1)):
    """a chip from above: its shadow, the pins along its sides, the body, and a plate on top (a blank one on the big chip)"""
    s = look.S()
    x, y, w, h = box
    body = C.mixc(s.ink, s.muted, 0.24)
    metal = C.mixc(tone('metal'), s.paper, 0.2)
    C.rect(ctx, x + p * 0.3, y + p * 0.4, w, h, C.alpha(s.ink, 0.35), p * 0.35)
    pw, pl = p * 0.34, p * 0.5
    for side, on in enumerate(pins):
        if not on:
            continue
        n = max(2, int((w if side % 2 == 0 else h) / (p * 0.8)) - 1)
        for i in range(n):
            f = (i + 0.5) / n
            if side == 0:
                C.rect(ctx, x + w * f - pw / 2, y - pl * 0.7, pw, pl, metal, pw * 0.2)
            elif side == 2:
                C.rect(ctx, x + w * f - pw / 2, y + h - pl * 0.3, pw, pl, metal, pw * 0.2)
            elif side == 1:
                C.rect(ctx, x + w - pl * 0.3, y + h * f - pw / 2, pl, pw, metal, pw * 0.2)
            else:
                C.rect(ctx, x - pl * 0.7, y + h * f - pw / 2, pl, pw, metal, pw * 0.2)
    look.block(ctx, lambda: C.rrect(ctx, x, y, w, h, p * 0.3), body, shadow=False)
    C.rect(ctx, x + p * 0.3, y + p * 0.3, w - p * 0.6, h - p * 0.6, C.mixc(body, s.paper, 0.07), p * 0.18)
    C.circle(ctx, x + p * 0.75, y + h - p * 0.75, p * 0.2, C.alpha(s.paper, 0.3))
    if kind == 'cpu':                                          # the heat spreader: a metal plate, blank for the film's label
        m = w * 0.13
        plate = C.mixc(metal, s.muted, 0.25)
        look.block(ctx, lambda: C.rrect(ctx, x + m, y + m, w - 2 * m, h - 2 * m, p * 0.5), plate, shadow=False)
        with C.clip(ctx, lambda: C.rrect(ctx, x + m, y + m, w - 2 * m, h - 2 * m, p * 0.5)):
            ctx.set_source(C.lgrad(x, y, x + w, y + h, [(0, C.alpha(s.paper, 0.22)), (0.5, C.alpha(s.paper, 0.0)), (1, C.alpha(s.ink, 0.14))]))
            ctx.paint()
        for qx, qy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            C.circle(ctx, x + m * 1.55 + (w - m * 3.1) * qx, y + m * 1.55 + (h - m * 3.1) * qy, p * 0.2, C.alpha(s.ink, 0.25))
    elif kind == 'mem':
        C.rect(ctx, x + w * 0.14, y + h * 0.3, w * 0.72, h * 0.4, C.mixc(body, s.paper, 0.2), p * 0.15)
    else:
        for q in range(3):
            C.rect(ctx, x + w * 0.2, y + h * (0.26 + 0.18 * q), w * (0.6, 0.42, 0.5)[q], h * 0.07, C.mixc(body, s.paper, 0.16), h * 0.03)


def _traces(ctx, pts, n, pitch, col, lw):
    """n thin parallel traces along a line"""
    for i in range(n):
        C.line(ctx, _offset(pts, (i - (n - 1) / 2) * pitch), col, lw)


def back(ctx, t, dial=0.0, **o):
    """the board, its fine traces and small parts, the lanes and the packets on them, then the chips over the lanes' ends"""
    W, H = C.W, C.H
    s = look.S()
    B = _board()
    p, jh = B['p'], B['jh']
    jx, jy = B['J']
    d = C.clamp(dial)
    jam = C.smooth(d)
    wide = landscape()
    board = C.mixc(tone('screen'), s.secondary, 0.22)
    fine = C.mixc(board, s.paper, 0.13)
    live = C.mixc(C.mixc(board, tone('ok'), 0.62), s.paper, 0.12)
    hot = C.mixc(tone('alarm'), s.paper, 0.08)
    metal = C.mixc(tone('metal'), s.paper, 0.2)
    cx, cy, cw, ch = B['cpu']
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, board)
        for j in range(int(H / (p * 1.6)) + 2):               # the weave of the board: a faint grid of dots
            for i in range(int(W / (p * 1.6)) + 2):
                C.rect(ctx, i * p * 1.6 - 1.5, j * p * 1.6 - 1.5, 3, 3, C.alpha(s.paper, 0.045))
    glow(ctx, (jx + cx + cw / 2) / 2, (jy + cy + ch / 2) / 2, max(W, H) * 0.55, C.mixc(board, s.paper, 0.5), 0.2)
    # ---- the fine traces under everything: buses between the chips, each with a pulse running down it now and then
    mem, io = B['mem'], B['io']
    if wide:
        fines = [(_dog((mem[2][0] + mem[2][2], mem[2][1] + mem[2][3] * 0.5), (cx + cw * 0.5, cy), 'h', 0.5), 7),
                 (_dog((io[0] + io[2], io[1] + io[3] * 0.4), (jx - jh * 2.2, jy + p * 2.6), 'h', 0.25) + [(jx - jh * 0.4, jy + p * 2.6)], 4),
                 (_dog((cx + cw * 0.5, cy + ch), (cx + cw * 0.5 - p * 5, H + p * 2), 'v', 0.3), 6),
                 ([(-p * 2, mem[0][1] + mem[0][3] * 0.5), (mem[0][0], mem[0][1] + mem[0][3] * 0.5)], 5),
                 (_dog((cx + cw, cy + ch * 0.5), (W + p * 2, cy + ch * 0.5 + p * 5), 'h', 0.35), 8),
                 (_dog((io[0] + io[2] * 0.5, io[1]), (-p * 2, io[1] - p * 7), 'v', 0.3), 3)]
    else:
        fines = [(_dog((mem[0][0] + mem[0][2] * 0.5, mem[0][1]), (cx, cy + ch * 0.6), 'v', 0.5), 6),
                 (_dog((io[0] + io[2], io[1] + io[3] * 0.4), (jx - p * 2.6, jy + jh * 2.4), 'h', 0.3) + [(jx - p * 2.6, jy + jh * 0.4)], 3),
                 (_dog((cx + cw * 0.5, cy), (cx + cw * 0.5 + p * 5, -p * 2), 'v', 0.3), 8),
                 ([(mem[2][0] + mem[2][2] * 0.5, mem[2][1] + mem[2][3]), (mem[2][0] + mem[2][2] * 0.5, io[1] - p * 4), (io[0] + io[2] * 0.6, io[1] - p * 4), (io[0] + io[2] * 0.6, io[1])], 3),
                 (_dog((cx + cw, cy + ch * 0.4), (W + p * 2, cy + ch * 0.4 - p * 4), 'h', 0.35), 5),
                 ([(-p * 2, mem[1][1] + mem[1][3] * 0.3), (mem[1][0], mem[1][1] + mem[1][3] * 0.3)], 3)]
    for k, (pts, n) in enumerate(fines):
        _traces(ctx, pts, n, p * 0.42, fine, p * 0.14)
        for q in (0, -1):
            for i in range(n):
                vx, vy = _offset(pts, (i - (n - 1) / 2) * p * 0.42)[q]
                if -p < vx < W + p and -p < vy < H + p:
                    C.circle(ctx, vx, vy, p * 0.2, fine)
        L = _cum(pts)[-1]
        u = ((t * 0.16 + k * 0.37) % 1.0) * 1.6                 # a pulse of signal down one trace of the bus
        if u < 1.0:
            lane_pts = _offset(pts, ((k * 3) % n - (n - 1) / 2) * p * 0.42)
            px, py, _ = _at(lane_pts, u * L)
            C.circle(ctx, px, py, p * 0.16, C.alpha(C.mixc(live, s.paper, 0.5), 0.9 * math.sin(u * math.pi)))
    # ---- small parts: silk marks, capacitors standing on the board, resistors, lamps, a mounting hole
    r = C.rnd(8)
    for (bx, by, bw, bh) in [B['cpu'], io] + mem:
        m = p * 0.9
        for qx, qy in ((0, 0), (1, 0), (0, 1), (1, 1)):         # corner marks printed round every chip
            ex, ey = bx - m + (bw + 2 * m) * qx, by - m + (bh + 2 * m) * qy
            C.line(ctx, [(ex + (p if qx == 0 else -p), ey), (ex, ey), (ex, ey + (p if qy == 0 else -p))], C.alpha(s.paper, 0.28), p * 0.09)
    for i, (kx, ky) in enumerate(B['caps']):
        C.circle(ctx, kx + p * 0.3, ky + p * 0.4, p * 1.0, C.alpha(s.ink, 0.35))
        look.block(ctx, lambda kx=kx, ky=ky: ctx.arc(kx, ky, p * 1.0, 0, C.TAU), C.mixc(metal, s.muted, 0.35), shadow=False)
        ctx.new_path(); ctx.arc(kx, ky, p * 0.98, -0.9, 0.9); ctx.close_path(); C.fill(ctx, C.alpha(s.ink, 0.3))
        C.circle(ctx, kx - p * 0.3, ky - p * 0.3, p * 0.34, C.alpha(s.paper, 0.2))
    spots = [(cx - p * 2.2, cy + ch * f) for f in (0.12, 0.88)] + [(cx + cw * f, cy + ch + p * 1.8) for f in (0.12, 0.3, 0.8)] + \
            [(io[0] + io[2] + p * 1.6, io[1] + io[3] * f) for f in (0.75, 0.95)] + [(m_[0] + m_[2] * 0.5, m_[1] - p * 1.4) for m_ in mem]
    for i, (rx, ry) in enumerate(spots):                       # resistors: a small body between two metal ends
        vert = i % 2 == 0
        w_, h_ = (p * 0.55, p * 1.3) if vert else (p * 1.3, p * 0.55)
        C.rect(ctx, rx - w_ / 2 + p * 0.1, ry - h_ / 2 + p * 0.14, w_, h_, C.alpha(s.ink, 0.3), p * 0.08)
        C.rect(ctx, rx - w_ / 2, ry - h_ / 2, w_, h_, metal, p * 0.08)
        C.rect(ctx, rx - (w_ / 2 if vert else w_ * 0.26), ry - (h_ * 0.26 if vert else h_ / 2), w_ if vert else w_ * 0.52, h_ * 0.52 if vert else h_,
               C.mixc((s.ink, s.accent, s.soft)[i % 3], board, 0.35))
    lamps = [(io[0] + io[2] * 0.25, io[1] - p * 1.3), (io[0] + io[2] * 0.55, io[1] - p * 1.3), (cx + cw + p * 1.6, cy + ch - p * 0.8),
             (mem[0][0] - p * 1.5, mem[0][1] + p * 0.8), (jx + jh + p * 1.3, jy + jh + p * 1.3)]
    for i, (lx, ly) in enumerate(lamps):                       # status lamps: each blinks at its own slow rate, and turns with the dial
        v = r.random()
        lit = [C.smooth(C.clamp((v - d * k) / 0.1 + 1)) for k in (0.6, 1.1)]
        col = C.mixc(C.mixc(tone('alarm'), s.accent, lit[0]), tone('ok'), lit[1])
        on = 0.3 + 0.7 * C.smooth(C.clamp(0.5 + 1.4 * math.sin(t * r.uniform(1.2, 3.2) + i * 2.1)))
        C.rect(ctx, lx - p * 0.34, ly - p * 0.34, p * 0.68, p * 0.68, C.mixc(s.ink, s.muted, 0.2), p * 0.12)
        C.circle(ctx, lx, ly, p * 0.2, C.alpha(C.mixc(col, s.paper, 0.25), on))
        glow(ctx, lx, ly, p * 1.1, col, 0.4 * on)
    hx, hy = (p * 1.9, H - p * 1.9) if wide else (p * 1.9, p * 1.9)
    C.circle(ctx, hx, hy, p * 1.1, metal); C.circle(ctx, hx, hy, p * 0.62, C.mixc(board, s.ink, 0.6))
    # ---- the lanes: the free one in the middle of the main bus, then every lane packets run on
    free = B['free']
    C.line(ctx, B['main_in'], C.mixc(board, s.ink, 0.3), p * 0.62)
    C.line(ctx, B['main_out'], C.mixc(board, s.ink, 0.3), p * 0.62)
    C.line(ctx, free, C.mixc(live, s.paper, 0.2), p * 0.2)
    L = _cum(free)[-1]
    for i in range(int(L / (p * 2.6))):                        # its marks: small arrowheads pointing down the lane
        ax, ay, aa = _at(free, (i + 0.5) * p * 2.6)
        if math.hypot(ax - jx, ay - jy) < jh * 1.15 or min(math.hypot(ax - vx, ay - vy) for vx, vy in free[1:-1]) < p * 0.9:
            continue
        with C.at(ctx, ax, ay, rot=aa):
            C.line(ctx, [(-p * 0.3, -p * 0.2), (p * 0.12, 0), (-p * 0.3, p * 0.2)], C.alpha(s.paper, 0.5), p * 0.1)
    lens = {ln['k']: _cum(ln['pts'])[-1] for ln in B['lanes']}
    ins = {ln['k'] for ln in B['lanes'] if ln['role'] == 'in'}
    for ln in B['lanes']:
        pts = ln['pts']
        Lr = lens[ln['k']]
        C.line(ctx, pts, C.mixc(board, s.ink, 0.3), p * 0.62)
        if ln['role'] == 'in':
            q = _queue(d, Lr)
            C.line(ctx, pts, live, p * 0.26)
            if q > 1:                                           # the stretch the queue stands on turns to the alarm tone, and throbs
                part = _sub(pts, Lr - q, Lr)
                if part:
                    C.line(ctx, part, C.alpha(hot, 0.3 + 0.14 * math.sin(t * 5.0 + ln['k'])), p * 1.25)
                    C.line(ctx, part, hot, p * 0.26)
        else:
            C.line(ctx, pts, C.mixc(live, board, 0.55 * jam), p * 0.26)
    if o.get('packets', True):
        for k, i, sd, x, y, a, col, keep in flow(t, d, o.get('clearing', False)):
            if keep >= 0.996:                                   # a packet held in the queue fidgets a little
                Lr = lens[k]
                jit = p * 0.03 * jam * math.sin(t * 9.0 + i * 2.3) * C.clamp((_queue(d, Lr) - (Lr - sd)) / p) if k in ins else 0.0
                packet(ctx, x + jit * math.cos(a), y + jit * math.sin(a), a, col)
            else:
                C.group(ctx, lambda x=x, y=y, a=a, col=col: packet(ctx, x, y, a, col), keep)
    # ---- the chips, over the ends of the lanes; the junction's socket (its lid is in front())
    for i, m_ in enumerate(mem):
        _chip(ctx, m_, p, 'mem', pins=(0, 0, 1, 0) if wide else (0, 1, 0, 0))
    _chip(ctx, io, p, 'chip')
    _chip(ctx, B['cpu'], p, 'cpu')
    C.rect(ctx, jx - jh + p * 0.3, jy - jh + p * 0.4, jh * 2, jh * 2, C.alpha(s.ink, 0.35), p * 0.5)
    for q in range(4):                                         # pads where the lanes meet the junction, one under every lane
        main = (q % 2 == 0) == wide
        for f in ((-2, -1, 0, 1, 2) if main else (-1.5, -0.5, 0.5, 1.5)):
            with C.at(ctx, jx, jy, rot=q * math.pi / 2):
                C.rect(ctx, jh - p * 0.2, f * p - p * 0.19, p * 0.62, p * 0.38, metal, p * 0.08)
    if jam > 0.01:                                             # the jam's light over the board, throbbing round the junction
        k = 0.5 + 0.5 * math.sin(t * 5.0)
        glow(ctx, jx, jy, max(W, H) * 0.28, s.ink, jam * 0.2)       # the board darkens round the jam (red laid on its green would only grey it)
        glow(ctx, jx, jy, jh * 3.4, tone('alarm'), jam * (0.2 + 0.14 * k))
        with C.bleed():
            C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(tone('alarm'), jam * (0.012 + 0.012 * k)))


def front(ctx, t, dial=0.0, **o):
    """what stands over the lanes: the junction's lid with its light and its buffer gauge, and a fan turning over one corner"""
    W, H = C.W, C.H
    s = look.S()
    B = _board()
    p, jh = B['p'], B['jh']
    jx, jy = B['J']
    d = C.clamp(dial)
    jam = C.smooth(d)
    body = C.mixc(s.ink, s.muted, 0.3)
    look.block(ctx, lambda: C.rrect(ctx, jx - jh, jy - jh, jh * 2, jh * 2, p * 0.7), body, shadow=False)
    C.rect(ctx, jx - jh + p * 0.3, jy - jh + p * 0.3, jh * 2 - p * 0.6, jh * 2 - p * 0.6, C.mixc(body, s.paper, 0.1), p * 0.5)
    lamp = C.mixc(tone('ok'), s.accent, C.clamp(d * 2.2)) if d < 0.5 else C.mixc(s.accent, tone('alarm'), C.clamp((d - 0.5) * 2.6))
    beat = (1 - jam) * (0.82 + 0.18 * math.sin(t * 1.6)) + jam * (0.6 + 0.4 * math.sin(t * 5.0))
    n = 16
    full = dict(pieces(n, d))
    for i in range(n):                                         # the buffer gauge round the light: it fills as the queue grows
        a = -math.pi / 2 + C.TAU * (i + 0.5) / n
        k = full.get(i, 0.0)
        seg = C.mixc(C.mixc(body, s.ink, 0.4), C.mixc(tone('ok'), tone('alarm'), C.clamp(i / (n - 1) * 1.3 - 0.15)), k)
        ctx.new_path(); ctx.arc(jx, jy, jh * 0.66, a - C.TAU / n * 0.36, a + C.TAU / n * 0.36); C.stroke(ctx, seg, p * 0.34, cap_round=False)
    C.circle(ctx, jx, jy, jh * 0.44, C.mixc(body, s.ink, 0.45))
    glow(ctx, jx, jy, jh * 1.5, lamp, 0.55 * beat)
    C.circle(ctx, jx, jy, jh * 0.34, C.mixc(C.mixc(lamp, s.ink, 0.25), C.mixc(lamp, s.paper, 0.2), beat))
    C.circle(ctx, jx - jh * 0.1, jy - jh * 0.12, jh * 0.1, C.alpha(s.paper, 0.35))
    # the fan: a frame over the corner of the board, its blades turning, its shadow under it
    fx, fy, fr = B['fan']
    with C.bleed():
        C.rect(ctx, fx - fr * 1.12 + p * 0.9, fy - fr * 1.12 + p * 1.2, fr * 2.24, fr * 2.24, C.alpha(s.ink, 0.3), fr * 0.2)
        frame = C.mixc(s.ink, s.muted, 0.22)

        def ring():
            """path: the fan's frame, a square with the round opening cut out"""
            C.rrect(ctx, fx - fr * 1.12, fy - fr * 1.12, fr * 2.24, fr * 2.24, fr * 0.2)
            ctx.new_sub_path(); ctx.arc_negative(fx, fy, fr, C.TAU, 0)
        ctx.new_path(); ring(); C.fill(ctx, frame)
        ctx.new_path(); ctx.arc(fx, fy, fr, 0, C.TAU); C.stroke(ctx, C.mixc(frame, s.paper, 0.14), p * 0.16)
        C.circle(ctx, fx, fy, fr, C.alpha(s.ink, 0.22))                  # the air under the blades, darker than the board
        for i in range(7):
            a = t * 3.6 + i * C.TAU / 7
            ctx.new_path(); ctx.move_to(fx + math.cos(a) * fr * 0.24, fy + math.sin(a) * fr * 0.24)
            ctx.curve_to(fx + math.cos(a + 0.3) * fr * 0.6, fy + math.sin(a + 0.3) * fr * 0.6, fx + math.cos(a + 0.62) * fr * 0.9, fy + math.sin(a + 0.62) * fr * 0.9,
                         fx + math.cos(a + 0.75) * fr * 0.93, fy + math.sin(a + 0.75) * fr * 0.93)
            ctx.arc_negative(fx, fy, fr * 0.93, a + 0.75, a + 0.18)
            ctx.curve_to(fx + math.cos(a + 0.05) * fr * 0.6, fy + math.sin(a + 0.05) * fr * 0.6, fx + math.cos(a - 0.1) * fr * 0.4, fy + math.sin(a - 0.1) * fr * 0.4,
                         fx + math.cos(a) * fr * 0.24, fy + math.sin(a) * fr * 0.24)
            ctx.close_path(); C.fill(ctx, C.alpha(C.mixc(frame, s.muted, 0.35), 0.92))
        C.circle(ctx, fx, fy, fr * 0.27, frame)
        C.circle(ctx, fx, fy, fr * 0.13, C.mixc(frame, s.paper, 0.18))
        for q in range(4):
            a = q * math.pi / 2 + math.pi / 4
            C.circle(ctx, fx + math.cos(a) * fr * 1.38, fy + math.sin(a) * fr * 1.38, p * 0.34, C.mixc(tone('metal'), s.ink, 0.2))
