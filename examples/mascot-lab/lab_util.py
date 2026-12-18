"""Small helpers for the mascot lab: the brand palette as rig colours."""
import json
import os


def palette(path=None):
    """{name: (r, g, b, 1)} from the lab's brand.json"""
    path = path or os.path.join(os.path.dirname(__file__), 'brand.json')
    cols = json.load(open(path))['colors']
    return {k: tuple(int(v[i:i + 2], 16) / 255 for i in (1, 3, 5)) + (1.0,) for k, v in cols.items()}
