"""Take a Rive file (.riv) apart: its artboards, bones, constraints, draw rules and what each animation keys.

    python3 tools/rive_anatomy.py <rive-runtime>/include/rive/generated file.riv              # counts per artboard
    python3 tools/rive_anatomy.py <rive-runtime>/include/rive/generated file.riv Head --keys  # one artboard, every key

For studying how real Rive characters are built (docs/MASCOT-RESEARCH.md, "Rive files taken apart"). It reads the
type and property tables from rive-runtime's generated headers (github.com/rive-app/rive-runtime, MIT), so it
follows the format as the runtime does. Read only; it writes nothing. Files of the 7.x format; an older file says so.
Other people's .riv files are their work: study them, never copy their drawings into a film.
"""
import collections, glob, re, struct, sys

ANIM = ('LinearAnimation', 'KeyedObject', 'KeyedProperty', 'KeyFrame')
MACHINE = ('StateMachine', 'StateTransition', 'Transition', 'BlendState', 'BlendAnimation', 'EntryState', 'ExitState',
           'AnyState', 'AnimationState', 'Listener', 'LayerState')
SHOWN = ('Bone', 'RootBone', 'IKConstraint', 'DistanceConstraint', 'TransformConstraint', 'TranslationConstraint',
         'RotationConstraint', 'ScaleConstraint', 'DrawRules', 'DrawTarget', 'Solo', 'ClippingShape', 'Skin',
         'NestedArtboard', 'FollowPathConstraint')
REFS = ('targetId', 'sourceId', 'drawableId', 'drawTargetId', 'activeComponentId')


def tables(gen):
    """type names by key, property names by key and each property's field type, from the generated headers"""
    tkey, pkey = {}, {}
    for f in glob.glob(gen + '/**/*_base.hpp', recursive=True):
        s = open(f).read()
        m = re.search(r'class (\w+)Base\b', s)
        if not m:
            continue
        t = re.search(r'static const uint16_t typeKey = (\d+);', s)
        if t:
            tkey[int(t.group(1))] = m.group(1)
        for n, v in re.findall(r'static const uint16_t (\w+)PropertyKey = (\d+);', s):
            pkey[m.group(1) + 'Base::' + n] = (int(v), m.group(1) + '.' + n)
    ftype, cur = {}, None
    for line in open(gen + '/core_registry.hpp').read().splitlines():
        m = re.match(r'  static void set(Uint|Double|String|Id|Bool|Color|Int|Callback)\(Core', line)
        if m:
            cur = m.group(1)
            continue
        if re.match(r'  static ', line):
            cur = None
        m = cur and re.search(r'case (\w+Base::\w+)PropertyKey:', line)
        if m and m.group(1) in pkey:
            ftype.setdefault(pkey[m.group(1)][0], {'Id': 'Uint', 'Int': 'Uint', 'Callback': 'Uint'}.get(cur, cur))
    return tkey, {v[0]: v[1] for v in pkey.values()}, ftype


def varuint(b, i):
    """(value, next position) of the variable-length whole number at b[i]"""
    r = s = 0
    while True:
        c = b[i]
        i += 1
        r |= (c & 0x7f) << s
        s += 7
        if not c & 0x80:
            return r, i


def read(path, tkey, pname, ftype):
    """every object in the file, in order: (type name, {property name: value})"""
    b = open(path, 'rb').read()
    if b[:4] != b'RIVE':
        raise SystemExit('not a Rive file')
    i = 4
    major, i = varuint(b, i)
    minor, i = varuint(b, i)
    _, i = varuint(b, i)
    if major != 7:
        raise SystemExit('format %d.%d: this reader knows 7.x' % (major, minor))
    toc = []
    while True:
        k, i = varuint(b, i)
        if k == 0:
            break
        toc.append(k)
    bits = []
    for _ in range((len(toc) + 3) // 4):                       # four 2-bit field types in each 32-bit word
        w = struct.unpack_from('<I', b, i)[0]
        i += 4
        bits += [(w >> (2 * j)) & 3 for j in range(4)]
    tocft = {k: ('Uint', 'String', 'Double', 'Color')[bits[n]] for n, k in enumerate(toc)}
    objs = []
    while i < len(b):
        t, i = varuint(b, i)
        props = {}
        while True:
            k, i = varuint(b, i)
            if k == 0:
                break
            ft = ftype.get(k) or tocft.get(k)
            if ft == 'Bool':
                v, i = b[i], i + 1
            elif ft == 'Uint':
                v, i = varuint(b, i)
            elif ft == 'Double':
                v, i = struct.unpack_from('<f', b, i)[0], i + 4
            elif ft == 'Color':
                v, i = struct.unpack_from('<I', b, i)[0], i + 4
            elif ft == 'String':
                n, i = varuint(b, i)
                v, i = b[i:i + n].decode('utf8', 'replace'), i + n
            else:
                raise SystemExit('unknown property %d on %s' % (k, tkey.get(t, t)))
            props[pname.get(k, str(k)).split('.')[-1]] = v
        objs.append((tkey.get(t, str(t)), props))
    return objs


def artboards(objs):
    """objects grouped per artboard; component ids are indexes into `objs` of the artboard"""
    out, cur = [], None
    for t, p in objs:
        if t == 'Artboard':
            cur = dict(name=p.get('name'), objs=[(t, p)], anims=[])
            out.append(cur)
        elif cur is None or t.startswith(MACHINE) or t.startswith(('DataBind', 'DataConverter')):   # these hang off the file, not the artboard
            continue
        elif t == 'LinearAnimation':
            cur['anims'].append(dict(name=p.get('name'), p=p, keyed=[]))
        elif t == 'KeyedObject':
            cur['anims'][-1]['keyed'].append([p.get('objectId'), []])
        elif t == 'KeyedProperty':
            cur['anims'][-1]['keyed'][-1][1].append([p.get('propertyKey'), []])
        elif t.startswith('KeyFrame'):
            cur['anims'][-1]['keyed'][-1][1][-1][1].append(p)
        else:
            cur['objs'].append((t, p))
    return out


def main():
    """the command line: print each artboard, its parts and what its animations key"""
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    tkey, pname, ftype = tables(sys.argv[1])
    objs = read(sys.argv[2], tkey, pname, ftype)
    want = next((a for a in sys.argv[3:] if not a.startswith('--')), None)
    keys = '--keys' in sys.argv
    for ab in artboards(objs):
        if want and ab['name'] != want:
            continue
        O = ab['objs']

        def name(i, up=2):
            """an object's name; an unnamed one is called by its type and the nearest named parent"""
            if not (isinstance(i, int) and 0 <= i < len(O)):
                return '-'
            t, p = O[i]
            if p.get('name') or not up:
                return p.get('name') or t
            return '%s@%s' % (t, name(p.get('parentId'), up - 1))
        print('\n=== %s  %s' % (ab['name'], dict(collections.Counter(t for t, _ in O).most_common(12))))
        for t, p in O:
            if t in SHOWN:
                rest = {k: (name(v) if k in REFS else round(v, 2) if isinstance(v, float) else v)
                        for k, v in p.items() if k not in ('name', 'parentId')}
                print('  %-22s %-22s in %-20s %s' % (t, p.get('name', ''), name(p.get('parentId')), rest))
        for a in ab['anims']:
            c = collections.Counter()
            for oid, kps in a['keyed']:
                for pk, kfs in kps:
                    c['%s.%s' % (O[oid][0] if isinstance(oid, int) and oid < len(O) else '?',
                                 pname.get(pk, str(pk)).split('.')[-1])] += len(kfs)
            print('  animation %-24s %s' % (a['name'], dict(c.most_common(8))))
            if keys:
                for oid, kps in a['keyed']:
                    for pk, kfs in kps:
                        vals = ['%s:%s' % (k.get('frame', 0), round(k['value'], 2) if isinstance(k.get('value'), float)
                                           else name(k['value']) if pname.get(pk, '').endswith('drawTargetId') and 'value' in k
                                           else k.get('value', '-')) for k in kfs]
                        print('      %-22s %-24s %s' % (name(oid), pname.get(pk, str(pk)).split('.')[-1], ' '.join(vals)))


if __name__ == '__main__':
    main()
