"""A cartoon world map: simplified coastlines (longitude, latitude), a flat projection and the drawing.

The outlines are hand-simplified from public-domain geography, accurate to a degree or two: enough for Portugal,
Africa, India and Brazil to be known at a glance, not for navigation. They cover the Americas' east side, Europe,
Africa, the Middle East and South Asia (the Atlantic and Indian Ocean world); add more as films need them.

    pr = geo.proj(lon0=-100, lat0=50, ppd=8.6, x0=0, y0=320)    # pixels per degree, top-left corner
    geo.world(ctx, pr, fill='secondary')
    x, y = pr(-9.1, 38.7)                                         # Lisbon on screen
"""
import math
from . import core as C
from . import look

# each a closed outline of (lon, lat)
LAND = {
    'south_america': [
        (-77.5, 7.5), (-77, 8.5), (-72, 12), (-63, 10.5), (-60, 8.5), (-52, 5), (-50, 0), (-44, -2.5), (-38, -3.5),
        (-35, -5.5), (-35, -9), (-38.5, -13), (-39, -17.5), (-41, -22), (-44, -23), (-48.5, -26), (-50, -30),
        (-53, -33.7), (-57.5, -35), (-56.7, -36.4), (-58, -38.5), (-62, -39), (-65, -41), (-63.5, -42.6),
        (-65.5, -45), (-67.5, -46.5), (-66, -48), (-69, -51), (-68.5, -52.5), (-71, -54), (-74.5, -52.5),
        (-75.5, -48), (-74, -43), (-73.5, -37), (-71.5, -30), (-70.3, -18), (-75.5, -15), (-81, -6), (-80, -2),
        (-80, 1), (-78.8, 1.8), (-77.3, 4)],
    'north_america': [
        (-77.4, 8.6), (-79, 9.5), (-81.5, 9), (-83.7, 11), (-83.4, 15.2), (-88, 16), (-87, 21.5), (-90.4, 21),
        (-91, 18.8), (-94.5, 18.2), (-97, 20), (-97.7, 22), (-97.3, 27.5), (-94, 29.5), (-89, 30.2), (-84, 30),
        (-82.8, 28.5), (-81.8, 26.8), (-80.4, 25.2), (-80, 27), (-81, 31.5), (-78, 33.8), (-76, 35), (-76, 38),
        (-74, 40.5), (-70, 41.7), (-70, 43.5), (-66, 45), (-64, 48.5), (-56, 50), (-55, 52), (-60, 56), (-95, 62),
        (-130, 62), (-130, 7.5), (-80, 7.5)],
    'cuba': [(-85, 21.9), (-81, 23.1), (-77, 21.7), (-74.2, 20.2), (-77.6, 19.9), (-80.5, 21.8)],
    'hispaniola': [(-74.4, 18.5), (-72.8, 19.9), (-68.4, 18.6), (-68.7, 18.2), (-71.4, 17.6), (-74.3, 18.3)],
    'africa': [
        (-5.9, 35.8), (-9.8, 30), (-13, 27.5), (-17, 21), (-17.5, 14.7), (-16.7, 12.5), (-15, 11), (-13.2, 9),
        (-11.5, 7), (-7.5, 4.4), (-3, 5), (1, 5.9), (4.5, 6.3), (8.5, 4.5), (9.7, 3.5), (9.5, 1), (9.3, -1.5),
        (12, -5), (13.2, -8.8), (13.6, -12), (11.8, -17), (14.5, -22.5), (15.2, -27), (17, -30), (18.4, -34),
        (20, -34.8), (22.5, -34), (25.6, -33.8), (28, -32.5), (30.9, -29.9), (32.5, -28.5), (32.6, -26),
        (35.5, -24), (35.4, -21.5), (34.8, -19.8), (36.9, -17.8), (40.5, -15.5), (40.5, -10.5), (39.2, -7),
        (39.5, -4.6), (41.5, -1.7), (44, 1.8), (46.5, 4.5), (49.5, 8.5), (51.2, 11.8), (48, 11.2), (44.5, 10.5),
        (43.3, 12.6), (41.7, 14.5), (39.5, 15.8), (38.5, 18), (37.2, 21), (35.5, 24), (33.9, 27.3), (32.5, 29.9),
        (32.3, 31.2), (29.5, 31), (25, 31.6), (20, 31), (19.6, 30.4), (15.5, 31.4), (11, 33.3), (10.2, 36.9),
        (8.5, 36.9), (3, 36.8), (-1, 35.2)],
    'madagascar': [(49.3, -12), (50.5, -15.5), (49.5, -17), (47.1, -24.9), (45.2, -25.5), (43.8, -23.5),
                   (44.4, -20), (44, -17), (46.3, -15.7), (48, -13.5)],
    'eurasia': [
        (-9.3, 43), (-8.9, 41.5), (-9.5, 38.7), (-8.8, 37), (-6, 36.2), (-5.4, 36), (-2, 36.7), (0, 38.7),
        (0.5, 40.5), (3.2, 42), (3.5, 43.3), (6, 43.1), (8.5, 44.4), (10.3, 43), (12.3, 41.7), (15.6, 38),
        (18.5, 40.2), (16, 41.8), (13.5, 43.6), (12.3, 45.3), (13.7, 45.7), (19.5, 41.8), (19.4, 40.3), (21, 38),
        (23, 36.5), (24, 38), (22.8, 40.5), (26, 40.8), (26.2, 39.5), (27.3, 37), (30, 36.3), (36, 36.6),
        (35.9, 34.6), (34.5, 31.5), (34.2, 31.3), (34.9, 29.5), (35.2, 28), (37, 25), (39, 21.5), (41, 18),
        (42.7, 15.5), (43.3, 12.7), (45, 12.8), (48.5, 14), (52, 15.6), (55.5, 17.5), (57.5, 18.9), (59.8, 22.5),
        (58.5, 23.6), (56.4, 24.9), (56.4, 26.4), (57.3, 25.8), (61.5, 25.1), (66.5, 25.4), (68, 23.8),
        (68.6, 22.3), (70, 20.8), (72.6, 21.2), (72.8, 19), (73.3, 16), (74.5, 13.3), (75.8, 11), (76.5, 9),
        (77.5, 8.1), (78.2, 8.9), (79.9, 10.3), (80.3, 13), (80.2, 15.5), (82.2, 16.6), (84.8, 19.3), (87, 21.5),
        (88.7, 21.6), (90.5, 22.5), (92, 21.2), (94.3, 18.5), (97.5, 16.5), (98.5, 10), (100.5, 13.5),
        (103, 10.5), (106, 9), (109, 12), (108, 16), (106.5, 19.5), (110, 21), (118, 24.5), (122, 30), (121, 35),
        (125, 40), (140, 45), (150, 62), (10, 62), (5, 58), (8, 54), (4.5, 52.5), (2, 51), (1.6, 50.9),
        (-1.6, 49.7), (-4.5, 48.4), (-1.2, 46), (-1.6, 43.4), (-8, 43.7)],
    'great_britain': [(-5.7, 50.1), (1.4, 51.2), (1.7, 52.8), (-0.3, 54), (-2, 56), (-3, 58.5), (-5, 58.5),
                      (-6, 56), (-3, 54.5), (-4.6, 53.3), (-5.3, 51.7)],
    'ireland': [(-10, 51.6), (-6, 52), (-6, 54.5), (-8.5, 55), (-10, 53.5)],
    'sri_lanka': [(79.8, 8), (80.2, 9.8), (81.9, 7.5), (81.2, 6.2), (80, 6.1)],
}

# places a film may point at: (lon, lat)
PLACES = {
    'lisboa': (-9.1, 38.7), 'cabo_verde': (-23.6, 15.1), 'cabo_da_boa_esperanca': (18.5, -34.4),
    'calicute': (75.8, 11.3), 'porto_seguro': (-39.1, -16.4), 'salvador': (-38.5, -13.0),
    'canarias': (-15.5, 28.1), 'goa': (73.8, 15.5), 'rio': (-43.2, -22.9),
}


def proj(lon0, lat0, ppd, x0=0.0, y0=0.0):
    """a flat (equirectangular) projection: (lon, lat) -> screen (x, y), lon0/lat0 at the screen point x0, y0"""
    return lambda lon, lat: (x0 + (lon - lon0) * ppd, y0 + (lat0 - lat) * ppd)


def outline(ctx, pr, name):
    """path: one land outline from LAND, projected"""
    C.poly(ctx, [pr(lon, lat) for lon, lat in LAND[name]])


def world(ctx, pr, fill='secondary', names=None, shadow=False):
    """draw the land masses in the look (one block each, flat by default)"""
    for n in (names or LAND):
        look.block(ctx, lambda n=n: outline(ctx, pr, n), fill, shadow=shadow)


def route(pts, n=200):
    """a smooth path through (x, y) points (Catmull-Rom), as n screen points"""
    out = []
    P = [pts[0]] + list(pts) + [pts[-1]]
    segs = len(pts) - 1
    for i in range(n + 1):
        u = i / n * segs
        j = min(int(u), segs - 1)
        f = u - j
        p0, p1, p2, p3 = P[j], P[j + 1], P[j + 2], P[j + 3]
        f2, f3 = f * f, f * f * f
        out.append(tuple(0.5 * (2 * p1[a] + (-p0[a] + p2[a]) * f + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * f2
                                + (-p0[a] + 3 * p1[a] - 3 * p2[a] + p3[a]) * f3) for a in (0, 1)))
    return out


def trail(ctx, pts, k, col, lw, dash=None):
    """draw the first k (0..1) of a path of screen points, solid or dashed (dash=(on, off) in points). Its tip moves
    smoothly and is where heading(pts, k) says"""
    if k <= 0 or len(pts) < 2:
        return
    tip = heading(pts, k)[0]
    n = min(len(pts) - 1, int((len(pts) - 1) * C.clamp(k))) + 1          # the points the tip has passed
    if dash is None:
        C.line(ctx, pts[:n] + [tip], col, lw)
        return
    on, off = dash
    for i in range(0, n, on + off):
        C.line(ctx, pts[i:min(n, i + on + 1)] + ([tip] if n <= i + on else []), col, lw)


def heading(pts, k):
    """the point k (0..1) along a path and its direction in radians"""
    n = len(pts)
    i = min(n - 2, max(0, int((n - 1) * C.clamp(k))))
    (x0, y0), (x1, y1) = pts[i], pts[i + 1]
    f = (n - 1) * C.clamp(k) - i
    return (C.mix(x0, x1, f), C.mix(y0, y1, f)), math.atan2(y1 - y0, x1 - x0)
