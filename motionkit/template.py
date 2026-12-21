"""A template: one film, many versions. The film declares its fields; each version fills them.

Beside the film, template.json lists the fields, with a default and a limit for each:

    {"name": "Thank you", "file_name": "community",
     "fields": {
       "first_name": {"type": "text",  "max": 14, "default": "Sam"},
       "members":    {"type": "int",   "min": 1, "max": 9999999, "default": 1200},
       "color":      {"type": "color", "brand": "customer", "default": "#17B8A6"},
       "logo":       {"type": "image", "optional": true, "default": ""},
       "voice":      {"type": "audio", "optional": true, "default": "", "max_s": 2.5}}}

In the film, before anything is drawn:

    from motionkit import template
    V = template.load()             # this version's values: the defaults, or one row of the batch
    template.apply_brand(V)         # after style.load: each colour field sets its brand colour
    V.first_name, V.members ...

The batch (python -m motionkit.batch) hands every row to the film in the MK_VALUES environment variable, after
checking it here. Kinds: text (max letters), int (min, max), color (#RRGGBB, may set a brand colour),
image (a PNG file; empty when optional), audio (a .wav, .mp3 or .m4a file no longer than "max_s" seconds),
choice (one of "options").
"""
import json, os, re, subprocess

ENV = 'MK_VALUES'
FILES = {'image': ('.png',), 'audio': ('.wav', '.mp3', '.m4a')}     # the kinds that name a file


class Values(dict):
    """the values of one version: V.name or V['name']"""
    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError:
            raise AttributeError(f'"{k}" is not a field of this template') from None


def spec(folder='.'):
    """template.json of a film folder"""
    with open(os.path.join(folder, 'template.json'), encoding='utf-8') as f:
        return json.load(f)


def coerce(field, v):
    """a value as its field's kind (a CSV gives every value as text)"""
    kind = field.get('type', 'text')
    if kind == 'int':
        if isinstance(v, float) and v.is_integer():          # 1200.0, as a spreadsheet's JSON may write it
            return int(v)
        return int(str(v).replace(',', '').replace('_', '').strip())
    return '' if v is None else str(v).strip()


def problems(sp, row, base='.'):
    """what is wrong with one row: unknown or missing fields, values past their limits, missing files"""
    out = []
    fields = sp['fields']
    for k in row:
        if k not in fields:
            out.append(f'"{k}" is not a field (fields: {", ".join(fields)})')
    for k, f in fields.items():
        v = row.get(k, None)
        if v is None or str(v).strip() == '':
            if not f.get('optional') and 'default' not in f:
                out.append(f'{k}: missing')
            continue
        kind = f.get('type', 'text')
        try:
            v = coerce(f, v)
        except ValueError:
            out.append(f'{k}: "{v}" is not a whole number'); continue
        if kind == 'text' and 'max' in f and len(v) > f['max']:
            out.append(f'{k}: "{v}" has {len(v)} letters, the template allows {f["max"]}')
        if kind == 'int' and not f.get('min', -1e18) <= v <= f.get('max', 1e18):
            out.append(f'{k}: {v} is outside {f.get("min")}..{f.get("max")}')
        if kind == 'color' and not re.fullmatch(r'#[0-9a-fA-F]{6}', v):
            out.append(f'{k}: "{v}" is not a colour like #17B8A6')
        if kind == 'choice' and v not in f.get('options', []):
            out.append(f'{k}: "{v}" is not one of {f.get("options")}')
        if kind in FILES:
            p = v if os.path.isabs(v) else os.path.join(base, v)
            if not p.lower().endswith(FILES[kind]):
                out.append(f'{k}: {v} must be a {" or ".join(FILES[kind])} file')
            elif not os.path.exists(p):
                out.append(f'{k}: {v} does not exist')
            elif kind == 'audio' and 'max_s' in f and seconds(p) > f['max_s']:
                out.append(f'{k}: {v} lasts {seconds(p):.2f} s, the template allows {f["max_s"]} s')
    return out


def seconds(path):
    """how long a sound file lasts, from ffprobe"""
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def fill(sp, row, base='.'):
    """the full values of one row: its own values over the defaults, file paths made absolute"""
    out = Values()
    for k, f in sp['fields'].items():
        v = row.get(k)
        if v is None or str(v).strip() == '':
            v = f.get('default', '')
        if v is None or str(v).strip() == '':
            out[k] = None if f.get('type') == 'int' else ''       # an optional field with no default, left empty
            continue
        v = coerce(f, v)
        if f.get('type') in FILES and v and not os.path.isabs(v):
            v = os.path.abspath(os.path.join(base, v))
        out[k] = v
    return out


def load(folder='.'):
    """this version's values: the row in MK_VALUES if the batch set one, else the template's defaults"""
    sp = spec(folder)
    row = json.loads(os.environ[ENV]) if os.environ.get(ENV) else {}
    bad = problems(sp, row, folder)
    if bad:
        raise ValueError('template values: ' + '; '.join(bad))
    return fill(sp, row, folder)


def apply_brand(values, folder='.'):
    """every colour field that names a brand colour ("brand": "customer") sets it on the current brand"""
    from . import core, style
    for k, f in spec(folder)['fields'].items():
        if f.get('type') == 'color' and f.get('brand') and values[k]:       # an optional colour left empty keeps the brand's
            c = core.hexc(values[k])
            style.CURRENT.colors[f['brand']] = c
            setattr(style.CURRENT, f['brand'], c)
