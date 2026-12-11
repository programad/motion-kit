"""The camera: one transform applied to every shot. Slow moves between keys, a punch on a hit, a shake after an impact.

    CAM = Camera()
    CAM.key(0.0, zoom=1.08, x=1100, y=500)      # start a little closer, looking right of centre
    CAM.key(3.0, zoom=1.0)                      # ease back to the whole picture by 3 s
    CAM.punch(5.2)                              # a quick push-in that settles (lands ON 5.2)
    CAM.shake(5.2, 0.8)                         # and a shake

The shake moves the picture sideways first, a third as much up and down, and rolls it slightly. It is never a
bounce on the beat. Draw backdrops with look.backdrop (it ignores the camera) and grounds wider than the screen,
so a move never shows a bare edge.
"""
import math
from . import core as C


class Camera:
    """one view for the whole film: eased keys, punches and shakes"""
    def __init__(self):
        self.keys = []          # (t, zoom, x, y, ease)
        self.punches = []       # (t, amount, dur)
        self.shakes = []        # (t, amount, dur)
        self.cuts = []          # times of the camera's own cuts (a new framing inside a shot)
        self.swings = []        # (t, ry, rx, dur): the picture swings like a page in space (post: fx.tilt)

    def key(self, t, zoom=1.0, x=None, y=None, ease=C.inout):
        """be at this zoom, looking at (x, y), at second t. The camera eases there from the key before"""
        self.keys.append((t, zoom, C.W / 2 if x is None else x, C.H / 2 if y is None else y, ease))
        self.keys.sort(key=lambda k: k[0])
        return self

    def punch(self, t, amount=0.05, dur=0.45):
        """a quick push-in that lands on t and settles"""
        self.punches.append((t, amount, dur)); return self

    def shake(self, t, amount=1.0, dur=0.45):
        """a sideways shake that starts at t and dies away"""
        self.shakes.append((t, amount, dur)); return self

    def swing(self, t, ry=0.22, rx=0.05, dur=1.6):
        """the whole picture swings like a page in 3-D on a hit at t: it turns by ry (and nods by rx), springs back
        past straight once and settles. The film's post() applies it: fr = fx.tilt(fr, *CAM.swing_at(t))"""
        self.swings.append((t, ry, rx, dur)); return self

    def swing_at(self, t):
        """(rx, ry) of the swings at t, for fx.tilt: eased in over 0.25 s, then a damped spring back to 0"""
        rx = ry = 0.0
        for st, a, b, dur in self.swings:
            if st - 0.25 <= t < st + dur:
                if t < st:
                    k = C.smooth(C.lin(t, st - 0.25, st))
                else:
                    u = C.lin(t, st, st + dur)
                    k = math.cos(u * math.pi * 1.5) * (1 - u) ** 2
                ry += a * k
                rx += b * k
        return rx, ry

    def cut(self, t, zoom=1.0, x=None, y=None):
        """hold the previous view until t, then jump (for a cut between shots that frame differently)"""
        self.cuts.append(t)
        if self.keys:
            p = self.keys[-1]
            self.keys.append((t - 1e-4, p[1], p[2], p[3], C.inout))
        return self.key(t, zoom, x, y)

    def view(self, t):
        """(zoom, x, y): what the camera looks at"""
        ks = self.keys
        if not ks:
            z, x, y = 1.0, C.W / 2, C.H / 2
        elif t <= ks[0][0]:
            _, z, x, y, _ = ks[0]
        elif t >= ks[-1][0]:
            _, z, x, y, _ = ks[-1]
        else:
            for a, b in zip(ks, ks[1:]):
                if a[0] <= t < b[0]:
                    k = b[4](C.lin(t, a[0], b[0]))
                    z, x, y = C.mix(a[1], b[1], k), C.mix(a[2], b[2], k), C.mix(a[3], b[3], k)
                    break
        for pt, amt, dur in self.punches:
            if pt - 0.08 <= t < pt + dur:
                z *= 1 + amt * (C.lin(t, pt - 0.08, pt) if t < pt else 1 - C.out_cubic(C.lin(t, pt, pt + dur)))
        return z, x, y

    def jitter(self, t):
        """(dx, dy, roll) of the shake at t"""
        dx = dy = roll = 0.0
        for st, amt, dur in self.shakes:
            if st <= t < st + dur:
                k = (1 - C.lin(t, st, st + dur)) ** 2 * amt
                dx += C.noise1(t * 19, 1) * 22 * k
                dy += C.noise1(t * 17, 2) * 7 * k
                roll += C.noise1(t * 13, 3) * 0.012 * k
        return dx, dy, roll

    def apply(self, ctx, t, p=1.0):
        """put the view on the drawing context (the renderer calls it). p is the depth of a layer: 1 the subject's
        plane, 0.2 far away (it moves a fifth as much), 1.4 near (it moves more). depth.layer uses it."""
        z, x, y = self.view(t)
        dx, dy, roll = self.jitter(t)
        if p != 1.0:
            z = max(0.05, 1 + (z - 1) * p)
            x, y = C.W / 2 + (x - C.W / 2) * p, C.H / 2 + (y - C.H / 2) * p
            dx, dy, roll = dx * p, dy * p, roll * p
        ctx.translate(C.W / 2 + dx, C.H / 2 + dy)
        ctx.rotate(roll)
        ctx.scale(z, z)
        ctx.translate(-x, -y)

    def still(self, t):
        """is the camera at rest at t (no punch, no shake in progress)?"""
        return not any(pt - 0.08 <= t < pt + dur for pt, _, dur in self.punches) and \
               not any(st <= t < st + dur for st, _, dur in self.shakes) and \
               not any(st - 0.25 <= t < st + dur for st, _, _, dur in self.swings)
