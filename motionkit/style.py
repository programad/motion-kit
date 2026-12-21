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
    'outline': 0,           # px. 0 = flat (the default); 1.5 to 3 a light line; above 3 needs "bold_outline": true
    'bold_outline': False,  # a heavy ink line is a style's choice (the sticker style), never the default
    'shadow': [0, 0],       # px offset of the hard shadow. [0, 0] = none
    'shadow_color': 'ink',  # a colour name from "colors"
    'radius': 28,           # px, corner radius of cards
    'grain': 0.02,          # 0..0.06, film grain laid over the finished frame
    'pattern': 'dots',      # backdrop texture: dots, grid, none
    'manner': None,         # how shapes are drawn, when not flat: a name from motionkit/manners.py (marker, hud, terminal...)
    'manner_opts': {},      # numbers the manner reads (hatch gap, line weight...); see the manner's docstring
    'finish': [],           # what lies over the finished frame: steps of motionkit/finish.py, e.g. [["scanlines", {"strength": 0.1}]]
    'hand': None,           # the hand-drawn line: {"wobble": 1.6, "boil": 8, "misreg": [3, 2], "text": 0.5, "paper": 0.12}
}

BOLD = 3.0      # px: the heaviest outline a brand may use without saying "bold_outline": true


def luminance(c):
    """how bright a colour looks, 0 (black) to 1 (white), as WCAG measures it"""
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])


def contrast(a, b):
    """the WCAG contrast ratio of two colours, 1 to 21 (4.5 and more reads well as text)"""
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


class Style:
    """a loaded brand: every colour as an attribute (S.primary), outline, shadow, radius, grain, pattern, hand"""
    def __init__(self, d, base='.'):
        self.raw = d
        self.base = base
        self.name = d['name']
        self.colors = {k: core.hexc(v) for k, v in d['colors'].items()}
        for k, v in self.colors.items():
            setattr(self, k, v)
        self.outline = float(d['outline'])
        if self.outline > BOLD and not d.get('bold_outline'):
            raise SystemExit(f'{d["name"]}: outline {self.outline:g} px is a heavy border. The kit draws flat or with a light '
                             f'line (up to {BOLD:g} px); a heavy line is a style\'s choice: add "bold_outline": true to '
                             f'brand.json if this look wants it (docs/RULES.md, Layout)')
        self.shadow = tuple(d['shadow'])
        self.shadow_color = self.colors.get(d['shadow_color'], self.colors['ink'])
        self.radius = float(d['radius'])
        self.grain = float(d['grain'])
        self.pattern = d['pattern']
        self.manner = d.get('manner')
        self.manner_opts = dict(d.get('manner_opts') or {})
        self.finish = list(d.get('finish') or [])
        h = {**dict(wobble=0.0, boil=8, misreg=(0.0, 0.0), text=0.5, paper=0.0), **(d.get('hand') or {})}
        h['misreg'] = tuple(h['misreg'])
        self.hand = h                              # 'paper' is for the film's post(): fx.paper(fr, S.hand['paper'])
        core.HAND.update({k: h[k] for k in ('wobble', 'boil', 'misreg', 'text')})
        for name, path in d['fonts'].items():
            core.add_font(name, os.path.join(base, path))

    def col(self, c):
        """a colour by name, or pass a tuple through; an unknown name says which names are close"""
        if not isinstance(c, str):
            return c
        if c not in self.colors:
            import difflib
            near = difflib.get_close_matches(c, self.colors, n=3, cutoff=0.4)
            raise KeyError(f'no colour {c!r} in the brand' + (f'; did you mean {", ".join(map(repr, near))}?' if near
                           else f'; it has {", ".join(sorted(self.colors))}'))
        return self.colors[c]

    def on(self, c):
        """the name of the text colour that reads best on c: 'ink' or 'paper' (for colours that come from data)"""
        return 'ink' if contrast(self.col(c), self.ink) >= contrast(self.col(c), self.paper) else 'paper'


CURRENT = Style(DEFAULTS)
_KIT_FONTS = dict(core.FONTS)


def use(S):
    """make an already loaded brand the current one again: for a film that changes its look between shots
    (load each brand once, keep the results, call use() first thing in a shot and in post())"""
    global CURRENT
    if S is CURRENT:
        return S
    CURRENT = S
    core.HAND.update({k: S.hand[k] for k in ('wobble', 'boil', 'misreg', 'text')})
    base = getattr(S, 'base', '.')
    want = dict(_KIT_FONTS, **{n: os.path.join(base, p) for n, p in S.raw['fonts'].items()})
    for name in set(core.FONTS) | set(want):
        if name in want and core.FONTS.get(name) != want[name]:
            core.add_font(name, want[name])
    return S


def load(path):
    """Read a brand file and make it the current style, with the kit's own fonts back wherever this brand names none.
    Returns it."""
    with open(path, encoding='utf-8') as f:
        d = json.load(f)
    merged = dict(DEFAULTS, **d)
    merged['colors'] = dict(DEFAULTS['colors'], **d.get('colors', {}))
    return use(Style(merged, os.path.dirname(os.path.abspath(path))))
