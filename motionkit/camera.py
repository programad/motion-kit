"""The camera: one transform applied to every shot. Slow moves between keys, a punch on a hit, a shake after an impact.

    CAM = Camera()
    CAM.key(0.0, zoom=1.08, x=1100, y=500)      # start a little closer, looking right of centre
    CAM.key(3.0, zoom=1.0)                      # ease back to the whole picture by 3 s
    CAM.punch(5.2)                              # a quick push-in that settles (lands ON 5.2)
    CAM.shake(5.2, 0.8)                         # and a shake

More moves, each one call (examples/camera-reel shows them):

    CAM.roll(2.0, 0.0).roll(4.0, 0.04)          # a slow Dutch tilt (radians); the view zooms just enough to hide corners
    CAM.handheld(0.0, 6.0, 1.0)                 # the frame breathes like a camera on a shoulder: slow, small, never a shake
    CAM.follow(lambda t: hero_xy(t), 3.0, 8.0)  # the view chases a moving thing on a soft spring, and lets go at the end
    CAM.crash(5.2, zoom=1.5, x=1200, y=400)     # a crash zoom that lands ON 5.2 and settles
    CAM.vertigo(6.0, 8.0, 0.35)                 # the far layers swell while the subject stays put (needs depth.layer)
    CAM.orbit(8.0, 12.0, 60, 0.25)              # a slow circular drift round the current view: an "alive" hold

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
        self.rolls = []         # (t, angle, ease): a keyed roll of the picture
        self.hands = []         # (t0, t1, amount, speed): handheld drift
        self.follows = []       # (fn, t0, t1, f, damp, blend)
        self.vertigos = []      # (t0, t1, amount, ease)
        self.orbits = []        # (t0, t1, radius, speed)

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

    def project_on_hit(self, t, ry=.22, rx=.05, dur=1.6):
        """Schedule an overscanned projective swing, automatically applied to the finished shot by the renderer."""
        if not all(math.isfinite(v) for v in (t, ry, rx, dur)) or dur <= 0 or max(abs(ry), abs(rx)) > .45:
            raise ValueError('perspective hit requires finite angles up to 0.45 rad and positive duration')
        if any(t-.25 < st+length and st-.25 < t+dur for st, _, _, length in getattr(self, '_cover_hits', ())):
            raise ValueError('perspective hits may not overlap')
        self._cover_hits = getattr(self, '_cover_hits', []) + [(t, ry, rx, dur)]
        return self

    def finish_frame(self, fr, t):
        """Apply only opt-in cover swings; legacy Camera.swing still belongs to the film's post hook."""
        for st, ry, rx, dur in getattr(self, '_cover_hits', ()):
            if st-.25 <= t < st+dur:
                from .fx import perspective_swing
                if t < st:
                    k = C.smooth(C.lin(t, st-.25, st))
                else:
                    u = C.lin(t, st, st+dur)
                    k = math.cos(u*math.pi*1.5)*(1-u)**2
                return perspective_swing(fr, rx*k, ry*k)
        return fr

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
            p = [k for k in self.keys if k[0] <= t]            # keys may be written in any order: the view before the cut
            p = p[-1] if p else self.keys[0]
            self.keys.append((t - 1e-4, p[1], p[2], p[3], C.inout))
        return self.key(t, zoom, x, y)

    def roll(self, t, angle=0.0, ease=C.inout):
        """be rolled by `angle` radians at second t (a Dutch tilt: 0.03 is uneasy, 0.08 is a lot). Eased from the
        roll key before; the view zooms in just enough that no corner of the picture shows"""
        self.rolls.append((t, angle, ease)); self.rolls.sort(key=lambda k: k[0]); return self

    def handheld(self, t0, t1, amount=1.0, speed=1.0):
        """between t0 and t1 the frame drifts like a camera held on a shoulder: a few px of slow wander and a hair
        of roll, fading in and out over half a second. Not a shake: nothing here follows the beat"""
        self.hands.append((t0, t1, amount, speed)); return self

    def follow(self, fn, t0, t1, f=1.2, damp=0.8, blend=0.5):
        """between t0 and t1 the view chases fn(t) -> (x, y) on a soft spring (it lags, then catches up), taking over
        from the keyed view during `blend` seconds at each end. The zoom stays with the keys"""
        self.follows.append((fn, t0, t1, f, damp, blend)); return self

    def crash(self, t, zoom=1.5, x=None, y=None, dur=0.3):
        """a crash zoom: hold the view, then rush to this zoom and point so that it lands ON t, and stay"""
        if self.keys:
            p = [k for k in self.keys if k[0] <= t - dur]
            p = p[-1] if p else self.keys[0]
            self.keys.append((t - dur, p[1], p[2], p[3], C.inout))
        self.punches.append((t - dur / 2, 0.0, dur))      # no extra push: it marks the move as a meant fast one (checks, pace)
        return self.key(t, zoom, x, y, ease=lambda v: 1 - (1 - C.smooth(v)) ** 2)

    def vertigo(self, t0, t1, amount=0.3, ease=C.inout):
        """the dolly zoom: from t0 to t1 the layers behind the subject swell (far ones most) while the subject's
        plane holds, and they stay swollen after t1 until the next cut. Needs the place drawn in depth.layer(...)"""
        self.vertigos.append((t0, t1, amount, ease)); return self

    def orbit(self, t0, t1, radius=40.0, speed=0.2):
        """between t0 and t1 the view drifts on a slow circle of `radius` px round where the keys put it (`speed`
        turns a second): a hold that stays alive. It eases in and out, so it can sit between two keys"""
        self.orbits.append((t0, t1, radius, speed)); return self

    def roll_at(self, t):
        """the keyed roll at t, in radians"""
        ks = self.rolls
        if not ks:
            return 0.0
        if t <= ks[0][0]:
            return ks[0][1]
        if t >= ks[-1][0]:
            return ks[-1][1]
        for a, b in zip(ks, ks[1:]):
            if a[0] <= t < b[0]:
                return C.mix(a[1], b[1], b[2](C.lin(t, a[0], b[0])))

    def _swell(self, t):
        """how much the far layers are swollen at t (vertigo), 0 when none"""
        v = 0.0
        for t0, t1, amount, ease in self.vertigos:
            if t >= t0:
                nxt = min([c for c in self.cuts if c > t0 + 1e-6] or [float('inf')])
                if t < nxt:
                    v += amount * ease(C.lin(t, t0, t1))
        return v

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
        for fn, t0, t1, f, damp, blend in self.follows:
            if t0 <= t <= t1:
                w = C.smooth(C.lin(t, t0, t0 + blend)) * (1 - C.smooth(C.lin(t, t1 - blend, t1)))
                if w > 0:
                    fx_ = C.follow(lambda u: fn(max(t0, min(t1, u)))[0], t, f, damp, 2.0, 1 / 120)
                    fy_ = C.follow(lambda u: fn(max(t0, min(t1, u)))[1], t, f, damp, 2.0, 1 / 120)
                    x, y = C.mix(x, fx_, w), C.mix(y, fy_, w)
        for t0, t1, radius, speed in self.orbits:
            if t0 <= t <= t1:
                w = C.smooth(C.lin(t, t0, t0 + 0.8)) * (1 - C.smooth(C.lin(t, t1 - 0.8, t1)))
                a = C.TAU * speed * (t - t0)
                x += radius * w * math.sin(a) / z
                y += radius * w * 0.6 * (1 - math.cos(a)) / z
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
        for t0, t1, amt, speed in self.hands:
            if t0 <= t <= t1:
                k = amt * C.smooth(C.lin(t, t0, t0 + 0.5)) * (1 - C.smooth(C.lin(t, t1 - 0.5, t1)))
                dx += (C.noise1(t * 0.55 * speed, 11) * 9 + C.noise1(t * 1.7 * speed, 12) * 2.5) * k
                dy += (C.noise1(t * 0.47 * speed, 13) * 6 + C.noise1(t * 1.9 * speed, 14) * 2.0) * k
                roll += C.noise1(t * 0.4 * speed, 15) * 0.004 * k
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
        keyed = self.roll_at(t)
        hand = max([a * C.smooth(C.lin(t, t0, t0 + 0.5)) * (1 - C.smooth(C.lin(t, t1 - 0.5, t1)))
                    for t0, t1, a, _ in self.hands if t0 <= t <= t1] or [0.0])
        if keyed or hand:                       # zoom in just enough that a rolled or drifting frame shows no corner
            r = abs(keyed) + 0.005 * hand
            z *= (math.cos(r) + (C.W / C.H) * math.sin(r)) * (1 + 0.012 * hand)
            roll += keyed
        if p < 1.0:
            z *= 1 + self._swell(t) * (1 - p)   # vertigo: the far layers swell, the subject's plane holds
        ctx.translate(C.W / 2 + dx, C.H / 2 + dy)
        ctx.rotate(roll)
        ctx.scale(z, z)
        ctx.translate(-x, -y)

    def still(self, t):
        """is the camera at rest at t (no punch, no shake in progress)?"""
        return not any(pt - 0.08 <= t < pt + dur for pt, _, dur in self.punches) and \
               not any(st <= t < st + dur for st, _, dur in self.shakes) and \
               not any(st - 0.25 <= t < st + dur for st, _, _, dur in (*self.swings, *getattr(self, '_cover_hits', ())))
