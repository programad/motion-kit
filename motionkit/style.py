"""The brand: one JSON file holds every colour, font and line weight. A film never types a hex code.

    from motionkit import style
    S = style.load('brand.json')        # in the film, before anything is drawn
    S.primary, S.ink, S.outline ...     # colours are (r, g, b, a) tuples

To restyle every film of a brand, edit its brand.json. To get a different drawing manner (no outlines, soft
shadows, gradients...), replace look.py: the films call look.block / look.card / look.title, not cairo.
"""
import json, os
from . import core

DEFAULTS = {
    'name': 'Brand',
    'colors': {'bg': '#FFF3DC', 'ink': '#1B1E3C', 'paper': '#FFFFFF', 'primary': '#FF5A4E', 'secondary': '#17B8A6',
               'accent': '#FFC531', 'soft': '#B9A5FF', 'muted': '#8D8AA6'},
    'fonts': {},            # name -> path of a .ttf, relative to the brand file. 'display', 'text', 'mono' override the kit's
    'outline': 6,           # px. 0 = no outlines
    'shadow': [8, 8],       # px offset of the hard shadow. [0, 0] = none
    'shadow_color': 'ink',  # a colour name from "colors"
    'radius': 28,           # px, corner radius of cards
    'grain': 0.02,          # 0..0.06, film grain laid over the finished frame
    'pattern': 'dots',      # backdrop texture: dots, grid, none
}


class Style:
    """a loaded brand: every colour as an attribute (S.primary), outline, shadow, radius, grain, pattern"""
    def __init__(self, d, base='.'):
        self.raw = d
        self.name = d['name']
        self.colors = {k: core.hexc(v) for k, v in d['colors'].items()}
        for k, v in self.colors.items():
            setattr(self, k, v)
        self.outline = float(d['outline'])
        self.shadow = tuple(d['shadow'])
        self.shadow_color = self.colors.get(d['shadow_color'], self.colors['ink'])
        self.radius = float(d['radius'])
        self.grain = float(d['grain'])
        self.pattern = d['pattern']
        for name, path in d['fonts'].items():
            core.add_font(name, os.path.join(base, path))

    def col(self, c):
        """a colour by name, or pass a tuple through"""
        return self.colors[c] if isinstance(c, str) else c


CURRENT = Style(DEFAULTS)


def load(path):
    """Read a brand file and make it the current style. Returns it."""
    global CURRENT
    with open(path) as f:
        d = json.load(f)
    merged = dict(DEFAULTS, **d)
    merged['colors'] = dict(DEFAULTS['colors'], **d.get('colors', {}))
    CURRENT = Style(merged, os.path.dirname(os.path.abspath(path)))
    return CURRENT
