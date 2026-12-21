"""Check a storyboard before any shot is built: variety, pace, a prop and a hit in every shot, a running object that
grows, an ideas round, and enough kinds of seam. The craft behind each check is in docs/CRAFT.md.

A storyboard is `films/<slug>/storyboard.csv`, one row per shot (copy `examples/blank/storyboard.csv`):

    shot      a number or a short name
    start     seconds (on a beat; a change of place on a bar line)
    end       seconds; the next row starts here
    words     the words heard (empty for an instrumental stretch)
    place     where we are: a scene name, or 'graphic' for a picture that leaves the places
    framing   wide | medium | close | insert | graphic
    cast      who is on screen, '+' between names ('mum+robot'), 'none' for nobody
    colour    the main colour of the picture (a brand colour name)
    verb      what happens during the shot: something starts, arrives, breaks, falls, opens, is handed over
    prop      the thing on screen that acts the line (a receipt, a price tag, a prompt card...)
    running   the running object's size, starting with a number ('3 boxes', '40', '120 % of budget')
    hits      what lands on a beat or a word, ';' between them ('ding on "bell"; shake on the drop')
    seam      how this shot is entered: cut | smash | iris | whip | push | flash | brush | mist | smoke | snow | leak |
              wind | match | paint | dissolve | wipe | page | slide | blinds | clock | tiles | dots | doors | spin |
              panels | glitch (motionkit/transitions.py)
    lyric     where the words sit: left | right | top | bottom | centre | band | screen | none
    ideas     the other pictures thought of for this line and dropped, '|' between them (at least two)
    allow     (optional) a reason that lets this row break a pace or variety rule (a deadpan hold, a payoff)

    python -m motionkit.storyboard films/<slug>/storyboard.csv
    python -m motionkit.storyboard films/<slug>/storyboard.csv --film films/<slug>/film.py   # also match the shots

It prints every finding and exits 1 when there is one, like `render --check`. Do not loosen a limit to pass: change
the storyboard. A row that is meant to break a rule says why in `allow`.
"""
import argparse, csv, math, re, sys

COLS = ['shot', 'start', 'end', 'words', 'place', 'framing', 'cast', 'colour', 'verb', 'prop', 'running', 'hits',
        'seam', 'lyric', 'ideas']
FRAMINGS = {'wide', 'medium', 'close', 'insert', 'graphic'}
SEAMS = {'cut', 'smash', 'iris', 'whip', 'push', 'flash', 'brush', 'mist', 'smoke', 'snow', 'leak', 'wind', 'match', 'paint',
         'dissolve', 'wipe', 'page', 'slide', 'blinds', 'clock', 'tiles', 'dots', 'doors', 'spin', 'panels', 'glitch'}
LYRIC = {'left', 'right', 'top', 'bottom', 'centre', 'center', 'band', 'screen', 'none'}
VAGUE = {'', '-', 'none', 'n/a', 'na', 'tbd', 'todo', '?', 'something', 'some effect', 'effect', 'stuff'}

PACE_AVG = (2.0, 4.5)   # seconds: the average shot (about one per sung line; docs/CRAFT.md, section 3)
PACE_MAX = 8.0          # seconds: the longest shot without a reason in `allow`
SAME_FRAMING = 2        # the most shots in a row at the same framing
DIFFER = 2              # two neighbours differ in at least this many of place, framing, cast, colour
HIT_EVERY = 2.0         # seconds: at least one planned hit per this much film (docs/CRAFT.md, section 5)
IDEAS = 2               # dropped ideas a row lists, so the chosen picture beat at least two others


def _num(s):
    m = re.search(r'-?\d{1,3}(?:,\d{3})+(?!\d)|-?\d+(?:[.,]\d+)?', s or '')
    if not m:
        return None
    n = m.group(0)
    return float(n.replace(',', '') if re.fullmatch(r'-?\d{1,3}(?:,\d{3})+', n) else n.replace(',', '.'))     # 1,200 boxes; 1,5 l


def _cast(s):
    return frozenset(x.strip().lower() for x in re.split(r'[+,&/]', s or '') if x.strip()) or frozenset({'none'})


def load(path):
    """the storyboard's rows as dicts, with start, end and dur as floats"""
    with open(path, newline='', encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        if r.pop(None, None):
            raise SystemExit(f'{path}: the row of shot {r.get("shot") or "?"} has more cells than the header: a text with a comma in it '
                             f'goes between double quotes')
    rows = [r for r in rows if any((v or '').strip() for v in r.values())]
    for r in rows:
        for k in list(r):
            r[k] = (r[k] or '').strip()
        try:
            r['start'], r['end'] = float(r.get('start') or 0), float(r.get('end') or 0)
        except ValueError:
            raise SystemExit(f'{path}: shot {r.get("shot") or "?"} starts at {r.get("start")!r} and ends at {r.get("end")!r}: write both in '
                             f'seconds, like 12.5') from None
        r['dur'] = r['end'] - r['start']
    return rows


def check(rows, film_shots=None):
    """every finding, as lines of text; an empty list means the storyboard passes"""
    bad = []
    if not rows:
        return ['  the storyboard has no rows']
    missing = [c for c in COLS if c not in rows[0]]
    if missing:
        return [f'  missing columns: {", ".join(missing)} (copy examples/blank/storyboard.csv)']

    def say(r, msg):
        bad.append(f'  shot {r["shot"] or "?":>4} {r["start"]:7.2f}s  {msg}')

    dur = rows[-1]['end'] - rows[0]['start']
    # ---- every row on its own
    for r in rows:
        if r['dur'] <= 0:
            say(r, f'ends at {r["end"]} before it starts')
        if r['framing'].lower() not in FRAMINGS:
            say(r, f'framing {r["framing"]!r} is not one of {", ".join(sorted(FRAMINGS))}')
        if r['seam'].lower() not in SEAMS:
            say(r, f'seam {r["seam"]!r} is not one of {", ".join(sorted(SEAMS))}')
        if r['lyric'].lower() not in LYRIC:
            say(r, f'lyric {r["lyric"]!r} is not one of {", ".join(sorted(LYRIC))}')
        for col, why in (('verb', 'what happens during the shot'), ('prop', 'the thing that acts the line'),
                         ('hits', 'what lands on a beat or a word'), ('place', 'where we are')):
            if r[col].lower() in VAGUE:
                say(r, f'no {col}: write {why}')
        ideas = [x for x in r['ideas'].split('|') if x.strip()]
        if len(ideas) < IDEAS:
            say(r, f'ideas lists {len(ideas)} dropped picture(s): think of at least {IDEAS + 1} and keep the best')
        if r['dur'] > PACE_MAX and not r.get('allow'):
            say(r, f'{r["dur"]:.1f} s long: split it (a new framing or event inside), or say why in allow')
        nh = len([x for x in r['hits'].split(';') if x.strip() and x.strip().lower() not in VAGUE])
        nh += r['seam'].lower() not in ('cut', '')
        if nh < math.floor(r['dur'] / HIT_EVERY) and not r.get('allow'):
            say(r, f'{nh} hit(s) in {r["dur"]:.1f} s: plan one every {HIT_EVERY:.0f} s (a shake, a ding, a stamp, '
                   f'a counter tick)')
    # ---- the shots as a sequence
    for a, b in zip(rows, rows[1:]):
        if abs(a['end'] - b['start']) > 1e-3:
            say(b, f'starts at {b["start"]} but the shot before ends at {a["end"]}')
        same = [k for k in ('place', 'framing', 'colour') if a[k].lower() == b[k].lower()]
        same += ['cast'] if _cast(a['cast']) == _cast(b['cast']) else []
        if 4 - len(same) < DIFFER and not b.get('allow'):
            say(b, f'too close to the shot before (same {", ".join(same)}): change at least {DIFFER} of place, '
                   f'framing, cast, colour')
        if a['lyric'].lower() == b['lyric'].lower() not in ('none', 'band', 'screen') and a['words'] and b['words']:
            say(b, f'the words sit {b["lyric"]} again: alternate where the lyrics go')
    run = 1
    for a, b in zip(rows, rows[1:]):
        run = run + 1 if a['framing'].lower() == b['framing'].lower() else 1
        if run > SAME_FRAMING and not b.get('allow'):
            say(b, f'{run} {b["framing"]} shots in a row: at most {SAME_FRAMING}')
    # ---- the film as a whole
    avg = dur / len(rows)
    if not PACE_AVG[0] <= avg <= PACE_AVG[1]:
        bad.append(f'  pace: {len(rows)} shots in {dur:.1f} s is one every {avg:.1f} s; aim for {PACE_AVG[0]:.0f} '
                   f'to {PACE_AVG[1]:.1f} s (about one shot per line)')
    places = {r['place'].lower() for r in rows if r['framing'].lower() != 'graphic' and r['place'].lower() != 'graphic'}
    lo = 2 if dur < 45 else 3
    if not lo <= len(places) <= 6:
        bad.append(f'  places: {len(places)} ({", ".join(sorted(places))}); plan {lo} to 5, with one home scene')
    if not any(r['framing'].lower() == 'graphic' or r['place'].lower() == 'graphic' for r in rows) and dur >= 30:
        bad.append('  no graphic shot: leave the places at least once (a title burst, a grid of things, a phone close-up)')
    sizes = [(r, _num(r['running'])) for r in rows if _num(r['running']) is not None]
    if len({v for _, v in sizes}) < 3:
        bad.append('  running object: give its size in every shot it appears, starting with a number; it needs at '
                   'least three sizes to grow')
    else:
        body = sizes[:-2] if len(sizes) > 4 else sizes   # the last two may turn it round: that is the payoff
        for (ra, va), (rb, vb) in zip(body, body[1:]):
            if vb < va and not rb.get('allow'):
                say(rb, f'the running object shrinks ({va:g} to {vb:g}) before the payoff: it only grows until the turn')
    kinds = {r['seam'].lower() for r in rows[1:]} - {'cut', 'smash'}
    want = min(4, max(1, round(4 * dur / 120)))
    if len(kinds) < want:
        bad.append(f'  seams: {len(kinds)} kind(s) of transition ({", ".join(sorted(kinds)) or "only cuts"}); '
                   f'a film this long wants at least {want} (docs/CRAFT.md, section 5)')
    if film_shots is not None:
        if len(film_shots) != len(rows):
            bad.append(f'  the film has {len(film_shots)} shots and the storyboard {len(rows)}: keep them in step')
        else:
            for r, (t0, t1, *_) in zip(rows, film_shots):
                if abs(r['start'] - t0) > 0.05:
                    say(r, f'starts at {t0:.2f}s in the film: update the storyboard or the film')
    return bad


def main():
    """the command line: check a storyboard.csv and exit 1 on a finding"""
    ap = argparse.ArgumentParser(description='check a storyboard.csv before building the film (docs/CRAFT.md)')
    ap.add_argument('storyboard')
    ap.add_argument('--film', help='the film.py: its shots must match the storyboard rows')
    a = ap.parse_args()
    rows = load(a.storyboard)
    shots = None
    if a.film:
        from . import render
        shots = render.load(a.film).SHOTS
    bad = check(rows, shots)
    dur = rows[-1]['end'] - rows[0]['start'] if rows else 0
    if bad:
        print('STORYBOARD CHECK')
        print('\n'.join(bad))
    print(f'storyboard: {len(bad)} finding{"" if len(bad) == 1 else "s"} ({len(rows)} shots, {dur:.1f}s, '
          f'one every {dur / max(1, len(rows)):.1f} s)')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
