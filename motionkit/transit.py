"""Transit map: any process, journey or system drawn as a metro map. Lines keep to 0, 45 and 90 degrees, every name finds its own place.

    from motionkit import transit
    N = transit.Net(cell=100, at=(120, 260))                           # a grid of 100 px squares, its corner at (120, 260)
    N.line('Words', 'primary', [(0, 0), (4, 0), (9, 3)])               # grid points; the bends between them are found for you
    N.line('Sound', 'secondary', [(0, 4), (4, 4), (9, 3)])
    N.station('Idea', (0, 0)); N.station('Script', (2, 0)); N.station('Edit', (9, 3))      # two lines meet: an interchange
    N.draw(ctx, k)                                                     # k 0..1: the lines grow, stations and names follow
    N.train(ctx, 'Words', N.ride('Words', t - 2))                      # a train that stops at each station of the line

    python -m motionkit.transit out/map.png                            # the review picture (--strip: the map drawing itself)
    python -m motionkit.transit --check                                # its angles, its names, its growth

Lines that share a stretch run side by side. A name never touches a line, a station, another name or the legend; when one
has no place left, the map stops and says which. Every line of a map is a colour name of the brand. Design your own map:
the map, sign or line colours of a real transit system belong to somebody.
"""
import math

import cairo
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box as _box
from shapely.ops import unary_union

from . import core as C, lines, look, scenes

RIGHT = math.pi / 4
SIDES = {'e': (1, 0), 'w': (-1, 0), 'n': (0, -1), 's': (0, 1), 'ne': (1, -1), 'nw': (-1, -1), 'se': (1, 1), 'sw': (-1, 1)}


def _col(c):
    """a colour by its name in the brand (or the scenes' own mix), or a tuple as it is"""
    return scenes.tone(c) if c in scenes.TONES else look.S().col(c)


def _sign(v):
    return (v > 1e-9) - (v < -1e-9)


# ---------------------------------------------------------------- the line of a line
def octilinear(points):
    """a route through these points that only runs at 0, 45 and 90 degrees: where two points need a bend between them, the gentler one"""
    if len(points) < 2:
        raise ValueError('a route needs two points or more')
    out = [tuple(map(float, points[0]))]
    want = [tuple(map(float, p)) for p in points[1:]]
    for i, q in enumerate(want):
        p = out[-1]
        dx, dy = q[0] - p[0], q[1] - p[1]
        if not dx and not dy:
            raise ValueError(f'the point {q} comes twice in a row in a route')
        d = min(abs(dx), abs(dy))
        if d > 1e-9 and abs(abs(dx) - abs(dy)) > 1e-9:
            slant = (d * _sign(dx), d * _sign(dy))
            ways = [(p[0] + dx - slant[0], p[1] + dy - slant[1]), (p[0] + slant[0], p[1] + slant[1])]      # straight first, slant first
            after = want[i + 1] if i + 1 < len(want) else None

            def cost(knee):
                trip = ([out[-2]] if len(out) > 1 else []) + [p, knee, q] + ([after] if after else [])
                return sum(_turn(a, b, c) ** 2 for a, b, c in zip(trip, trip[1:], trip[2:]))
            out.append(min(ways, key=cost))
        out.append(q)
    keep = [out[0]]
    for a, b, c in zip(out, out[1:], out[2:]):
        if _turn(a, b, c) > 1e-6:
            keep.append(b)
    return keep + [out[-1]]


def _turn(a, b, c):
    """how far a route turns at b, 0 (straight on) to pi (back the way it came)"""
    d = math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(b[1] - a[1], b[0] - a[0])
    return abs((d + math.pi) % C.TAU - math.pi)


def beside(points, d):
    """the same route d to its right, every piece still at its own angle (two lines side by side keep one gap round a bend)"""
    if not d:
        return [tuple(p) for p in points]
    dirs = []
    for a, b in zip(points, points[1:]):
        n = math.dist(a, b)
        dirs.append(((b[0] - a[0]) / n, (b[1] - a[1]) / n))
    out = [(points[0][0] - dirs[0][1] * d, points[0][1] + dirs[0][0] * d)]
    for p, u, v in zip(points[1:], dirs, dirs[1:]):
        k = d / (1 + u[0] * v[0] + u[1] * v[1])                 # the corner of the two shifted pieces
        out.append((p[0] - (u[1] + v[1]) * k, p[1] + (u[0] + v[0]) * k))
    return out + [(points[-1][0] - dirs[-1][1] * d, points[-1][1] + dirs[-1][0] * d)]


def rounded(points, r, d=0.0, step=5.0):
    """the points of a route with its bends turned to arcs of radius r. d: how far beside its corridor it runs, so all bends of one corridor share a centre"""
    pts = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        th = _turn(a, b, c)
        side = _sign((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]))      # + : it turns to its right
        rr = max(2.0, r - d * side)
        la, lc = math.dist(a, b), math.dist(b, c)
        cut = min(rr * math.tan(th / 2), la * 0.5, lc * 0.5)
        rr = cut / math.tan(th / 2)
        u, v = ((b[0] - a[0]) / la, (b[1] - a[1]) / la), ((c[0] - b[0]) / lc, (c[1] - b[1]) / lc)
        p = (b[0] - u[0] * cut, b[1] - u[1] * cut)
        mx, my = p[0] - u[1] * rr * side, p[1] + u[0] * rr * side               # the middle of the arc
        a0 = math.atan2(p[1] - my, p[0] - mx)
        n = max(2, math.ceil(rr * th / step))
        pts += [(mx + rr * math.cos(a0 + side * th * i / n), my + rr * math.sin(a0 + side * th * i / n)) for i in range(n + 1)]
    return pts + [points[-1]]


def _trace(ctx, pts, col, lw, cap=cairo.LINE_CAP_ROUND):
    ctx.new_path()
    for i, p in enumerate(pts):
        (ctx.line_to if i else ctx.move_to)(*p)
    C.src(ctx, col)
    ctx.set_line_width(lw); ctx.set_line_cap(cap); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()


# ---------------------------------------------------------------- the map
class Net:
    """a transit map: add lines, stations, a river and a legend in any order, then `draw` it. The layout is found once, at the first draw"""

    def __init__(self, cell=100, at=(120, 200), width=20, size=25, bend=0.9, fname='text', room=None):
        """cell: px between grid points. width: px of a line. size: cap height of the names. bend: the radius of a bend, in cells.
        room: the box (x, y, w, h) every name stays in; without it, the picture less a margin"""
        self.cell, self.at0, self.w, self.size, self.r, self.fname = cell, at, width, size, bend * cell, fname
        self.gap = width * 0.3                                 # between lines side by side
        self.room = room or (48, 48, C.W - 96, C.H - 96)
        self.lines, self.stations, self.waters, self.key = {}, {}, [], None
        self._made = None

    # ------------------------------------------------ what is on it
    def line(self, name, col, points, lane=None):
        """a line of the map: a colour name of the brand and the grid points it passes, from its first station on. It bends by itself between them.
        lane: which side of a shared stretch it runs on (0 the middle, 1 to its right, -1 to its left); found by itself when left out"""
        if name in self.lines:
            raise ValueError(f'the line {name!r} is there already')
        self.lines[name] = dict(col=col, grid=octilinear(points), lane=lane)
        self._made = None
        return self

    def station(self, name, at, only=None, side=None):
        """a stop at a grid point, of every line that passes there (only: the names of the lines that stop). Two lines or more make an interchange.
        A line break in the name keeps its two lines; side ('n', 'se', 'e'...) asks for one place for the name"""
        if name in self.stations:
            raise ValueError(f'the station {name!r} is there already')
        if side is not None and side not in SIDES:
            raise ValueError(f'side is one of {", ".join(SIDES)}, not {side!r}')
        self.stations[name] = dict(grid=tuple(at), only=only, side=side)
        self._made = None
        return self

    def river(self, points, width=90, name=None, col='sky'):
        """water under the lines, on grid points like a line; its name is written along it where there is room"""
        self.waters.append(dict(grid=octilinear(points), width=width, name=name, col=col))
        self._made = None
        return self

    def legend(self, x, y, title='Lines', note=None, size=None):
        """a box at (x, y) px that names every line by its colour, and the ring of an interchange when note says what it is"""
        self.key = dict(x=x, y=y, title=title, note=note, size=size or self.size * 0.92)
        self._made = None
        return self

    def px(self, p):
        """where a grid point is in the picture"""
        return self.at0[0] + p[0] * self.cell, self.at0[1] + p[1] * self.cell

    # ------------------------------------------------ the layout
    def layout(self):
        """where everything is: {'lines': {name: points}, 'stops': {name: ...}, 'key': box or None}; found once, the same for every k"""
        if self._made:
            return self._made
        if not self.lines:
            raise ValueError('a map needs a line')
        lanes = self._lanes()
        made = dict(lines={}, straight={}, stops={}, key=None, waters=[])
        for name, l in self.lines.items():
            d = lanes[name] * (self.w + self.gap)
            pts = beside([self.px(p) for p in l['grid']], d)
            made['straight'][name] = pts
            made['lines'][name] = rounded(pts, self.r, d)
        shape = {n: LineString(p) for n, p in made['lines'].items()}
        for name, s in self.stations.items():
            made['stops'][name] = self._stop(name, s, made, shape)
        if self.key:
            made['key'] = self._key_box()
        self._name_places(made, shape)
        for w in self.waters:
            made['waters'].append(self._water(w, made, shape))
        self._made = made
        return made

    def _steps(self, grid):
        """the unit steps of a route on the grid (half cells), each as (low end, high end) and the way it is taken"""
        out = {}
        for a, b in zip(grid, grid[1:]):
            n = max(1, round(2 * max(abs(b[0] - a[0]), abs(b[1] - a[1]))))
            at = [(round(C.mix(a[0], b[0], i / n), 3), round(C.mix(a[1], b[1], i / n), 3)) for i in range(n + 1)]
            for p, q in zip(at, at[1:]):
                out[min(p, q), max(p, q)] = 1 if p < q else -1
        return out

    def _lanes(self):
        """the lane of every line: the middle one unless another line is there on a stretch they share"""
        steps = {n: self._steps(l['grid']) for n, l in self.lines.items()}
        lanes = {}

        def clash(name, lane, other):
            both = steps[name].keys() & steps[other].keys()
            return any(lane * steps[name][s] == lanes[other] * steps[other][s] for s in both)
        for name, l in sorted(self.lines.items(), key=lambda kv: kv[1]['lane'] is None):
            tries = [l['lane']] if l['lane'] is not None else [0, 1, -1, 2, -2, 3, -3]
            free = [v for v in tries if not any(clash(name, v, o) for o in lanes)]
            if not free:
                raise ValueError(f'the line {name!r} would lie on another one: give the lines of that stretch lanes of their own')
            lanes[name] = free[0]
        return lanes

    def _stop(self, name, s, made, shape):
        """a station: the point of each line it stops, how far along the line that is, its ring or its way out for a tick"""
        here = Point(self.px(s['grid']))
        reach = 4 * (self.w + self.gap)
        on = [n for n, l in self.lines.items() if (s['only'] is None or n in s['only'])
              and LineString([self.px(p) for p in l['grid']]).distance(here) < 1.0 and shape[n].distance(here) < reach + self.r]
        if not on:
            raise ValueError(f'no line passes the station {name!r} at {s["grid"]}')
        if s['only'] and set(s['only']) - set(on):
            raise ValueError(f'the station {name!r}: no line {", ".join(sorted(set(s["only"]) - set(on)))} there')
        stop = dict(on={}, ring=None, ends=set())
        for n in on:
            g = shape[n]
            along = g.project(here)
            p = g.interpolate(along)
            a, b = g.interpolate(max(0, along - 2)), g.interpolate(min(g.length, along + 2))
            m = math.hypot(b.x - a.x, b.y - a.y)
            stop['on'][n] = dict(at=(p.x, p.y), u=along / g.length, way=((b.x - a.x) / m, (b.y - a.y) / m))
            if min(along, g.length - along) < 2:
                stop['ends'].add(n)
        pts = [v['at'] for v in stop['on'].values()]
        stop['at'] = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
        if len(on) > 1:
            far = max(((p, q) for p in pts for q in pts), key=lambda pq: math.dist(*pq))
            pts = sorted(pts, key=lambda p: math.dist(p, far[0]))
            stop['ring'] = pts
            stop['shape'] = MultiPoint(pts).convex_hull.buffer(self.w * 1.02)
        else:
            stop['shape'] = Point(pts[0]).buffer(self.w * 0.5)
        return stop

    def _names(self, name):
        """the ways to write a name: on one line, or on two when it has a space"""
        if '\n' in name:
            return [name.split('\n')]
        words = name.split()
        halves = [[' '.join(words[:i]), ' '.join(words[i:])] for i in range(1, len(words))]
        return [[name]] + sorted(halves, key=lambda h: max(C.text_w(x, 1, self.fname) for x in h))[:1]

    def _candidates(self, name, stop):
        """[(cost, side, lines, box, tick)] of the places a name could stand, the best first"""
        out = []
        size, tick = self.size, self.w * 0.62
        single = stop['ring'] is None
        v = next(iter(stop['on'].values()))
        way = v['way']
        end = bool(stop['ends'])
        asked = self.stations[name]['side']
        for side, d in SIDES.items():
            if asked and side != asked:
                continue
            u = (d[0] / math.hypot(*d), d[1] / math.hypot(*d))
            normal = (-way[1], way[0])
            lean = u[0] * normal[0] + u[1] * normal[1]
            if single and not end and abs(lean) < 0.3:
                continue                                       # a name along its own line
            if single:
                s = _sign(lean) or 1
                out_at = (normal[0] * s, normal[1] * s)
                tip = (stop['at'][0] + out_at[0] * (self.w / 2 + tick), stop['at'][1] + out_at[1] * (self.w / 2 + tick))
                if end and abs(lean) < 0.3:                    # past the end of its line
                    tip = (stop['at'][0] + u[0] * self.w * 0.9, stop['at'][1] + u[1] * self.w * 0.9)
                    out_at = u
            else:
                x0, y0, x1, y1 = stop['shape'].bounds
                ray = LineString([stop['at'], (stop['at'][0] + u[0] * 900, stop['at'][1] + u[1] * 900)]).intersection(stop['shape'].exterior)
                tip, out_at = (ray.x, ray.y), u
                if d[0] and d[1]:                              # beside the ring's shoulder, clear of a line that goes on level
                    tip = (ray.x, y0 if d[1] < 0 else y1)
            g = size * 0.55
            for wrap, rows in enumerate(self._names(name)):
                w = max(C.text_w(r, size, self.fname) for r in rows)
                h = len(rows) * size + (len(rows) - 1) * size * 0.62
                for slide in ((0.0, 0.5) if d[0] and d[1] else (0.0,)):
                    x = tip[0] + g if d[0] > 0 else tip[0] - g - w if d[0] < 0 else tip[0] - w / 2
                    y = tip[1] + g if d[1] > 0 else tip[1] - g - h if d[1] < 0 else tip[1] - h / 2
                    if slide:                                  # level with the end of the tick, not above or below it
                        y = tip[1] - h / 2
                    elif d[0] and d[1] and abs(out_at[0]) < 0.3:      # above or under a level line, set flush with its tick
                        x += -g - self.w / 2 if d[0] > 0 else g + self.w / 2
                    cost = (1 - abs(lean)) * (1.2 if single and not end else 0.1) + 0.22 * wrap + (0.06 if d[1] > 0 else 0)
                    cost += 0.0 if not single or not slide or abs(out_at[0]) > 0.3 else 0.5
                    ink = _box(x, y, x + w, y + h + size * 0.28)      # with what hangs under the line of the letters
                    out.append((cost, side, rows, (x, y, w, h), ink, out_at if single else None))
        return sorted(out, key=lambda c: c[0])

    def _name_places(self, made, shape):
        """give every station's name a place: none touches a line, a station, the legend, the edge or another name"""
        rx, ry, rw, rh = self.room
        room = _box(rx, ry, rx + rw, ry + rh)
        pad = self.w * 0.28
        tracks = {n: g.buffer(self.w / 2 + pad) for n, g in shape.items()}
        keep = [s['shape'].buffer(pad) for s in made['stops'].values()]
        if made['key']:
            x, y, w, h = made['key']
            keep.append(_box(x - 12, y - 12, x + w + 12, y + h + 12))
        busy = unary_union(list(tracks.values()) + keep)
        todo = []
        for name, stop in made['stops'].items():
            fits = []
            for c in self._candidates(name, stop):
                if not room.contains(c[4]) or c[4].intersects(busy):
                    continue
                if c[5] and any(self._tick(stop, c[5]).intersects(tracks[n]) for n in shape if n not in stop['on']):
                    continue                                   # its tick would cross the line beside it
                fits.append(c)
            if not fits:
                raise ValueError(f'no clear place for the name {name!r}: move the station, shorten the name or make the cell larger')
            todo.append((name, fits))
        todo.sort(key=lambda t: len(t[1]))                     # the ones with the least choice choose first
        placed, tries = [], [0]

        def put(i):
            if i == len(todo):
                return True
            for c in todo[i][1]:
                tries[0] += 1
                if tries[0] > 40000:
                    return False
                b = c[4].buffer(self.size * 0.32, join_style=2)
                if any(b.intersects(o) for o in placed):
                    continue
                placed.append(c[4])
                made['stops'][todo[i][0]]['name'] = c
                if put(i + 1):
                    return True
                placed.pop()
            return False
        if not put(0):
            raise ValueError('the names of this map do not all fit: move some stations apart, or make the cell larger')

    def _tick(self, stop, way):
        """the tick of a single stop, as a line from the middle of its track"""
        p = stop['at']
        n = self.w / 2 + self.w * 0.62
        return LineString([p, (p[0] + way[0] * n, p[1] + way[1] * n)])

    def _water(self, w, made, shape):
        """a river's points, and where its name is written: (x, y, angle) or None"""
        flat_ = beside([self.px(p) for p in w['grid']], 0)
        out = dict(w, points=rounded(flat_, w['width'] * 1.3), say=None)
        if not w['name']:
            return out
        size = min(self.size, w['width'] * 0.3)
        tw = C.text_w(w['name'], size, self.fname, 0.12)
        rx, ry, rw, rh = self.room
        room = _box(rx, ry, rx + rw, ry + rh)
        busy = unary_union([g.buffer(self.w * 0.9) for g in shape.values()] + [s['name'][4].buffer(8) for s in made['stops'].values()]
                           + [s['shape'].buffer(10) for s in made['stops'].values()] + ([_box(*made['key'][:2], made['key'][0] + made['key'][2], made['key'][1] + made['key'][3]).buffer(10)] if made['key'] else []))
        best = None
        for a, b in zip(flat_, flat_[1:]):
            ang = math.atan2(b[1] - a[1], b[0] - a[0])
            if abs(ang) > math.pi / 2 + 1e-6:                  # never upside down
                ang -= math.copysign(math.pi, ang)
            long_ = math.dist(a, b)
            for i in range(1, 40):
                u = i / 40
                x, y = C.mix(a[0], b[0], u), C.mix(a[1], b[1], u)
                c, s = math.cos(ang), math.sin(ang)
                quad = Polygon([(x + p * c - q * s, y + p * s + q * c) for p, q in ((-tw / 2, -size * 0.7), (tw / 2, -size * 0.7), (tw / 2, size * 0.8), (-tw / 2, size * 0.8))])
                if min(u, 1 - u) * long_ < tw / 2 or not room.contains(quad) or quad.intersects(busy):
                    continue
                score = abs(u - 0.5) + (0 if abs(math.sin(ang)) < 0.8 else 1)
                if best is None or score < best[0]:
                    best = (score, x, y, ang, size, quad)
        if best is None:
            raise ValueError(f'no clear place for the name {w["name"]!r} on the river')
        out['say'] = best[1:]
        return out

    def _key_box(self):
        k = self.key
        s = k['size']
        rows = len(self.lines) + (1 if k['note'] else 0)
        said = list(self.lines) + ([k['note']] if k['note'] else [])
        w = max([C.text_w(n, s, 'text-medium') for n in said] + [C.text_w(k['title'], s * 1.1, self.fname) - s * 3.4]) + s * 3.4 + s * 2.6
        return k['x'], k['y'], w, s * (2.0 + 1.3 + 2.05 * rows + 0.55)

    # ------------------------------------------------ drawing it
    def shares(self, k, lag=0.35):
        """how far each line is drawn when the whole map is at k: they start one after another and grow at one speed"""
        made = self.layout()
        long_ = {n: LineString(p).length for n, p in made['lines'].items()}
        n, top = len(long_), max(long_.values())
        return {name: C.lin(k, lag * i / max(1, n - 1), lag * i / max(1, n - 1) + (1 - lag) * long_[name] / top) for i, name in enumerate(long_)}

    def draw(self, ctx, k=1.0, quiet=None, words=True):
        """the map at k (0 nothing, 1 all there): water, lines growing from their first station, then each station and its name as its line passes.
        k may be {line: 0..1} to run each by hand. quiet: {line: 0..1}, how far a line steps back so that another one leads. Returns `layout()`"""
        made = self.layout()
        ks = {n: C.clamp(k.get(n, 0.0)) for n in self.lines} if isinstance(k, dict) else self.shares(k)
        quiet = quiet or {}
        S = look.S()
        page = S.bg
        wet = 1.0 if isinstance(k, dict) else C.smooth(C.lin(k, 0.0, 0.12))
        with C.bleed():
            for w in made['waters']:
                _trace(ctx, w['points'], C.alpha(_col(w['col']), wet), w['width'])
        for w in made['waters']:
            if w['say'] and words and wet > 0.004:
                x, y, ang, size, _ = w['say']
                with C.at(ctx, x, y, rot=ang):
                    C.text(ctx, w['name'], 0, size / 2, size, C.alpha(C.mixc(_col(w['col']), S.ink, 0.72), wet), self.fname, track=0.12)
        tone = {n: C.mixc(_col(l['col']), C.mixc(page, S.muted, 0.28), C.smooth(C.clamp(quiet.get(n, 0.0)))) for n, l in self.lines.items()}
        head = {n: C.clamp(v / 0.92) for n, v in ks.items()}
        pop = lambda n, u: C.lin(ks[n], 0.92 * u, 0.92 * u + 0.08)     # a station comes up behind the head of its line
        barred = [made['lines'][n][0 if s['on'][n]['u'] < 0.5 else -1] for s in made['stops'].values() if not s['ring'] for n in s['ends']]
        for name, pts in made['lines'].items():
            if head[name] > 0.0005:
                part = lines._cut([pts], 0.0, head[name])
                grown = C.smooth(min(1.0, head[name] / 0.06))
                for p in part:
                    _trace(ctx, p, tone[name], self.w * grown, cairo.LINE_CAP_BUTT)
                    if head[name] < 1 or pts[-1] not in barred:   # a round head while it grows; a bar closes the end
                        C.circle(ctx, *p[-1], self.w * grown / 2, tone[name])
                    if pts[0] not in barred:
                        C.circle(ctx, *p[0], self.w * grown / 2, tone[name])
        for name, stop in made['stops'].items():
            seen = min(pop(n, v['u']) for n, v in stop['on'].items())
            if seen <= 0.0:
                continue
            j = C.out_back(C.clamp(seen))
            calm = min(C.clamp(quiet.get(n, 0.0)) for n in stop['on'])
            ink = C.mixc(S.ink, C.mixc(page, S.muted, 0.75), C.smooth(calm))
            if stop['ring']:
                self.ring(ctx, stop['ring'], j, ink)
            else:
                n, v = next(iter(stop['on'].items()))
                way = stop['name'][5]
                nx, ny = -v['way'][1], v['way'][0]
                reach = (self.w / 2 + self.w * 0.62) * j
                if n in stop['ends']:                          # the end of the line: a bar across it
                    x, y = v['at']
                    _trace(ctx, [(x - nx * reach, y - ny * reach), (x + nx * reach, y + ny * reach)], tone[n], self.w * 0.8 * min(1.0, j), cairo.LINE_CAP_BUTT)
                else:
                    x, y = v['at']
                    _trace(ctx, [(x, y), (x + way[0] * reach, y + way[1] * reach)], tone[n], self.w * 0.72, cairo.LINE_CAP_BUTT)
            if words:
                _, side, rows, (x, y, w, h), _, _ = stop['name']
                f = C.smooth(C.lin(seen, 0.25, 1.0))
                dx, dy = SIDES[side]
                slip = -0.5 * self.size * (1 - C.out_cubic(C.lin(seen, 0.25, 1.0)))
                align = 'l' if dx > 0 else 'r' if dx < 0 else 'c'
                tx = x if dx > 0 else x + w if dx < 0 else x + w / 2
                if f > 0.004:
                    for i, row in enumerate(rows):
                        C.text(ctx, row, tx + dx * slip, y + dy * slip + self.size * (1 + 1.62 * i), self.size, C.alpha(ink, f), self.fname, align)
        if made['key'] and words:
            self._draw_key(ctx, made['key'], 1.0 if isinstance(k, dict) else C.smooth(C.lin(k, 0.0, 0.1)), tone, ks)
        return made

    def ring(self, ctx, pts, j=1.0, ink=None):
        """the white capsule with a dark ring round the lines it joins. j: its size, 0..1 and a little past (a pop)"""
        if j <= 0.001:
            return
        S = look.S()
        mx, my = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        at = [(C.mix(mx, p[0], min(j, 1)), C.mix(my, p[1], min(j, 1))) for p in pts]
        if len(at) == 1 or math.dist(at[0], at[-1]) < 0.5:
            at = [at[0], (at[0][0] + 0.01, at[0][1])]
        _trace(ctx, at, ink or S.ink, self.w * 2.04 * j)
        _trace(ctx, at, S.paper, self.w * 1.28 * j)

    def _draw_key(self, ctx, box, f, tone, ks):
        if f <= 0.004:
            return
        S, k = look.S(), self.key
        x, y, w, h = box
        s = k['size']
        ctx.push_group()
        with look.card(ctx, x, y, w, h, 'paper', r=S.radius * 0.5, tag='legend', shadow=False):
            C.text(ctx, k['title'], x + s * 1.3, y + s * 2.3, s * 1.1, S.ink, self.fname, 'l')
            for i, name in enumerate(self.lines):
                yy = y + s * (4.6 + 2.05 * i)
                n = C.clamp(ks[name] / 0.06)
                if n > 0.01:
                    _trace(ctx, [(x + s * 1.7, yy - s / 2), (x + s * (1.7 + 1.9 * n), yy - s / 2)], tone[name], s * 0.78)
                C.text(ctx, name, x + s * 4.7, yy, s, S.ink, 'text-medium', 'l')
            if k['note']:
                yy = y + s * (4.6 + 2.05 * len(self.lines))
                old, self.w = self.w, s * 0.72
                self.ring(ctx, [(x + s * 2.1, yy - s / 2), (x + s * 3.2, yy - s / 2)])
                self.w = old
                C.text(ctx, k['note'], x + s * 4.7, yy, s, S.ink, 'text-medium', 'l')
        ctx.pop_group_to_source(); ctx.paint_with_alpha(f)

    # ------------------------------------------------ what moves on it
    def where(self, line, u):
        """(x, y, angle) at the share u of a line: to put a thing on it, or to send the camera along"""
        g = LineString(self.layout()['lines'][line])
        d = C.clamp(u) * g.length
        p, a, b = g.interpolate(d), g.interpolate(max(0, d - 1)), g.interpolate(min(g.length, d + 1))
        return p.x, p.y, math.atan2(b.y - a.y, b.x - a.x)

    def stops(self, line):
        """[(share of the line, name)] of the stations of a line, in the order it meets them"""
        return sorted((s['on'][line]['u'], n) for n, s in self.layout()['stops'].items() if line in s['on'])

    def ride(self, line, t, speed=420.0, wait=0.45):
        """the share of a line where a train is t seconds after it left the first station: it eases off, eases in, and waits at every stop"""
        long_ = LineString(self.layout()['lines'][line]).length
        at = [u for u, _ in self.stops(line)] or [0.0, 1.0]
        for a, b in zip(at, at[1:]):
            trip = max(0.35, (b - a) * long_ / speed)
            if t < trip:
                return C.mix(a, b, C.inout(C.clamp(t / trip)))
            t -= trip
            if t < wait:
                return b
            t -= wait
        return at[-1]

    def train(self, ctx, line, u, cars=3, a=1.0, ink=None):
        """a train on a line, its middle at the share u: short cars that bend round the corners with the track"""
        pts = self.layout()['lines'][line]
        long_ = LineString(pts).length
        car, gap = self.w * 2.1, self.w * 0.24
        whole = cars * car + (cars - 1) * gap
        head = C.clamp(u) * long_ + whole / 2
        head = min(max(head, whole + self.w), long_ - self.w)       # it stops with all its cars on the line
        S = look.S()
        cut = lambda a0, b0: lines._cut([pts], a0 / long_, b0 / long_)
        for p in cut(head - whole, head):
            _trace(ctx, p, C.alpha(ink or S.ink, a), self.w * 1.5)
        for i in range(cars):
            b = head - i * (car + gap)
            for p in cut(b - car, b):
                _trace(ctx, p, C.alpha(S.paper, a), self.w * 1.0, cairo.LINE_CAP_BUTT)
                if i in (0, cars - 1):                         # the rounded nose, and the tail
                    C.circle(ctx, *p[-1 if i == 0 else 0], self.w * 0.5, C.alpha(S.paper, a))
            for p in cut(b - car + self.w * 0.3, b - self.w * 0.3):
                _trace(ctx, p, C.alpha(_col(self.lines[line]['col']), a), self.w * 0.36, cairo.LINE_CAP_BUTT)

    # ------------------------------------------------ is it a good map
    def check(self):
        """what is wrong with this map, as lines (nothing when it is fine): angles off 45 degrees, names that touch something, a river's name off its water"""
        made, bad = self.layout(), []
        for name, pts in made['straight'].items():
            want = [_heading(a, b) for a, b in zip(self.lines[name]['grid'], self.lines[name]['grid'][1:])]
            for (a, b), w in zip(zip(pts, pts[1:]), want):
                got = _heading(a, b)
                if abs(got / RIGHT - round(got / RIGHT)) > 1e-6:
                    bad.append(f'{name}: a piece at {math.degrees(got):.1f} degrees')
                elif abs(math.remainder(got - w, C.TAU)) > 1e-6:
                    bad.append(f'{name}: too little room between two bends for its lane')
        ink = {n: s['name'][4] for n, s in made['stops'].items()}
        for w in made['waters']:
            if w['say']:
                ink[w['name']] = w['say'][4]
        if made['key']:
            x, y, w, h = made['key']
            ink['the legend'] = _box(x, y, x + w, y + h)
        said = list(ink)
        for i, a in enumerate(said):
            bad += [f'{a!r} lies on {b!r}' for b in said[i + 1:] if ink[a].intersects(ink[b])]
            bad += [f'{a!r} lies on the line {n!r}' for n, p in made['lines'].items() if LineString(p).buffer(self.w / 2).intersects(ink[a])]
            bad += [f'{a!r} lies on the station {n!r}' for n, s in made['stops'].items() if s['shape'].intersects(ink[a])]
        return bad


def _heading(a, b):
    return math.atan2(b[1] - a[1], b[0] - a[0])


# ---------------------------------------------------------------- the review picture
def sample():
    """the map of the review picture: how a film is made with this kit, as four lines and a river"""
    N = Net(cell=102, at=(140, 336), width=21, size=25)
    N.river([(-3, 4.5), (5, 4.5), (9, 8.5)], 96, 'River of second thoughts')
    N.line('Words', 'primary', [(0, 0), (4, 0), (6, 2), (16, 2)])
    N.line('Sound', 'secondary', [(0, 3), (4, 3), (6, 2), (16, 2)])
    N.line('Pictures', 'accent', [(0, 6), (5, 6), (11, 2), (13, 0), (16, 0)])
    N.line('Checks', 'violet', [(9, 0), (9, 5), (10, 6), (13, 6)])
    for name, at in (('Idea', (0, 0)), ('Outline', (1.5, 0)), ('Script', (3, 0)), ('Voice', (0, 3)), ('Beats', (2, 3)), ('Storyboard', (7, 2)),
                     ('Cast', (0, 6)), ('Places', (2, 6)), ('Style', (4, 6)), ('Brief', (9, 0)), ('First review', (9, 2)),
                     ('Contact sheet', (9, 4)), ('Edit', (11, 2)), ('Titles', (12, 1)), ('Thumbnail', (16, 0)), ('Mix', (13.5, 2)),
                     ('Premiere', (16, 2)), ('Fixes', (11, 6)), ('Last look', (13, 6))):
        N.station(name, at)
    return N.legend(1530, 610, 'Lines', 'change here')


def cases():
    """[(name, draw(ctx, t))] of what moves on a map, for the check that nothing turns up in one frame"""
    N = sample()
    return [('the map', lambda ctx, t: N.draw(ctx, C.lin(t, 1.0, 4.0))), ('a train', lambda ctx, t: N.train(ctx, 'Words', N.ride('Words', t))),
            ('a line steps back', lambda ctx, t: N.draw(ctx, 1.0, quiet={'Sound': C.lin(t, 1.0, 2.0)}))]


def picture(ctx, k=1.0, train=None):
    """the review picture: a made-up map with its title, at k of its growth. train: {line: share} for trains on it"""
    S = look.S()
    look.backdrop(ctx, 0.0, 'bg', pattern='none')
    N = sample()
    N.draw(ctx, k)
    look.title(ctx, 'How a film gets made', 104, 128, 58, 'ink', align='l', shadow=False)
    C.text(ctx, 'Take any line. Change where the rings are.', 106, 186, 27, S.muted, 'text-medium', 'l')
    for line, u in (train or {}).items():
        N.train(ctx, line, u)
    return N


STRIP = (0.12, 0.3, 0.45, 0.6, 0.8, 1.0)


def strip(path, cols=3, cw=620):
    """six moments of the review map drawing itself, on one picture"""
    from . import styles
    pad, ch = 10, int(cw * C.H / C.W)
    rows = -(-len(STRIP) // cols)
    sf = cairo.ImageSurface(cairo.FORMAT_RGB24, cols * (cw + pad) + pad, rows * (ch + pad) + pad)
    ctx = cairo.Context(sf)
    ctx.set_source_rgb(0.1, 0.1, 0.12); ctx.paint()
    for i, k in enumerate(STRIP):
        ctx.save()
        ctx.rectangle(pad + (i % cols) * (cw + pad), pad + (i // cols) * (ch + pad), cw, ch); ctx.clip()
        ctx.translate(pad + (i % cols) * (cw + pad), pad + (i // cols) * (ch + pad)); ctx.scale(cw / C.W, cw / C.W)
        picture(ctx, k)
        ctx.restore()
    return styles._save(sf, path)


if __name__ == '__main__':
    import argparse, sys
    from . import style, styles
    ap = argparse.ArgumentParser(description='the review picture of the transit map')
    ap.add_argument('png', nargs='?')
    ap.add_argument('--strip', action='store_true', help='six moments of the map drawing itself')
    ap.add_argument('--check', action='store_true', help='the review map: its angles, its names, nothing that turns up in one frame')
    a = ap.parse_args()
    style.load(styles.brand_of('transit-map'))
    if a.check or not a.png:
        from . import steady
        found = sample().check()
        print('\n'.join(found) or 'transit: every piece at a multiple of 45 degrees, no name touches anything')
        found += steady.check_cases('transit', cases(), t1=5.0)
        sys.exit(1 if found else 0)
    if a.strip:
        print(strip(a.png))
    else:
        sf = cairo.ImageSurface(cairo.FORMAT_RGB24, C.W, C.H)
        picture(cairo.Context(sf), train={'Words': 0.31, 'Pictures': 0.44})
        print(styles._save(sf, a.png))
