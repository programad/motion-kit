"""Checks on the rendered file itself: what only shows in the MP4 (pops, jumps, freezes, dips) and whether its sound
still lines up with the song.

    python -m motionkit.forensics out/film.mp4 --film film.py     # the picture and the sound, against the film
    python -m motionkit.forensics out/film.mp4                    # the picture only (cuts are guessed)
    python -m motionkit.forensics out/film.mp4 --film film.py --strip out/found.png   # and a sheet of each finding
    python -m motionkit.forensics --draw film.py [--all] [--strip out/found.png]      # before any render: the picture
                                                              # drawn at half size, in a minute or two; --all: listed
                                                              # findings too

The renderer runs it after every `--out`. It decodes the film small (160x90), compares every frame with its
neighbours in a 16 x 9 grid of cells, in grey and in each colour, and reports with their times:

  pop     a part of the picture changes in one frame and holds (a thing appears or vanishes with no ease), or
          changes for one frame and comes back (a one-frame flash)
  jump    the whole picture moves far more in one frame than in the frames around it (a skipped move, a jolt)
  frozen  nothing changes for longer than 1.5 s
  dip     the picture darkens or brightens for a moment and comes back (a flicker, a blank frame)
  sync    the sound of the film is more than 20 ms from the song (a trimmed start, a pad, a wrong rate), at its start
          or at its end (drift)

Cuts (the shots' and the camera's own), seams (transitions), camera punches and shakes (a hit is meant to jolt)
and the film's HOLDS are skipped. A finding that is meant (a smash cut to black, a strobe on
a hit) is listed in the film's `FORENSICS = [(t0, t1, 'why')]`. Every number here was set on the kit's own films:
docs/decisions.md.
"""
import argparse, multiprocessing as mp, os, subprocess, sys, tempfile
import numpy as np

W, H, GW, GH = 160, 90, 16, 9
POP = 22.0          # grey levels: the mean change of one cell that counts as a visible change in one frame
CALM = 0.25         # ... while the same cell changes less than this share of POP in the frames before and after
JUMP = 5.0          # a frame whose whole-picture change is this many times the change around it
JUMP_MIN = 8.0      # ... and at least this many grey levels
FROZEN = 3          # grey levels: when no pixel changes more than this, the picture is standing still (codec noise)
FROZEN_MAX = 1.5    # seconds
DIP = 0.18          # a dip: the mean brightness moves this share away from its neighbourhood and comes back
SYNC_MS = 20.0


def decode(path):
    """the film's frames, small, in colour: (n, 90, 160, 3) uint8 RGB, and its frame rate"""
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=r_frame_rate',
                        '-of', 'csv=p=0', path], capture_output=True, text=True, check=True).stdout.strip()
    a, b = r.split('/') if '/' in r else (r, 1)
    fps = float(a) / float(b)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'scale={W}:{H}:flags=area,format=rgb24',
                          '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3), fps


def _drawn_part(args):
    """frames a to b of a film, drawn k times the size of a decoded one and made as small, in a worker"""
    from . import core as C, render
    a, b, k = args
    out = np.empty((b - a, H, W, 3), np.uint8)
    for i in range(a, b):
        fr = render.frame(i / C.FPS, k * W / C.W)[..., 2::-1].reshape(H, k, W, k, 3).mean(axis=(1, 3), dtype=np.float32)
        out[i - a] = (fr + 0.5).astype(np.uint8)
    return out


def drawn(m, k=6, jobs=None):
    """the frames of a loaded film as decode() gives them, drawn from the code: no render needed. A 16:9 film only.
    k: drawn k times their size, 6 is half of 1080p (at a quarter, a shake or a tilt in post() moves by whole pixels
    that are big enough to look like jumps)"""
    from . import core as C
    if C.W * 9 != C.H * 16:
        raise SystemExit('--draw reads 16:9 films only: check the rendered file of this one')
    n = int(round(m.DUR * C.FPS))
    with mp.get_context('fork').Pool(jobs or os.cpu_count() or 1) as pool:
        return np.concatenate(pool.map(_drawn_part, [(a, min(n, a + 30), k) for a in range(0, n, 30)], chunksize=1)), float(C.FPS)


def _cells(d):
    """(n, H, W) -> (n, GH, GW): the mean of each cell"""
    n = d.shape[0]
    return d.reshape(n, GH, H // GH, GW, W // GW).mean(axis=(2, 4))


def _dilate(c):
    """each cell takes the largest value of itself and its eight neighbours"""
    p = np.pad(c, 1, mode='edge')
    return np.max([p[1 + dy:1 + dy + c.shape[0], 1 + dx:1 + dx + c.shape[1]] for dy in (-1, 0, 1) for dx in (-1, 0, 1)], axis=0)


def _skip_mask(n, fps, windows):
    """frames inside any (t0, t1) window, widened by a frame each side"""
    m = np.zeros(n, bool)
    for t0, t1 in windows:
        a, b = max(0, int(np.floor(t0 * fps)) - 1), min(n, int(np.ceil(t1 * fps)) + 2)
        m[a:b] = True
    return m


def picture(frames, fps, cuts=(), windows=(), holds=()):
    """findings in the picture: [(t, kind, detail)]. frames: grey, or RGB, where red, green and blue are read one by one
    too, because a red thing that turns teal can keep its grey. cuts: seconds of plain cuts; windows: (t0, t1) to skip
    (seams, listed findings); holds: (t0, t1) where standing still is meant"""
    if frames.ndim == 4:
        out = _plane((frames @ np.float32((0.2126, 0.7152, 0.0722)) + 0.5).astype(np.uint8), fps, cuts, windows, holds)
        for c, name in enumerate(('red', 'green', 'blue')):
            out += [(t, kind, f'{why} (in {name})') for t, kind, why in _plane(frames[..., c], fps, cuts, windows, holds)
                    if kind in ('pop', 'jump')]
        return _merge(out)
    return _plane(frames, fps, cuts, windows, holds)


def _plane(frames, fps, cuts, windows, holds):
    """the findings of picture() in one grey plane"""
    f = frames.astype(np.float32)
    n = len(f)
    if n < 5:
        return []
    d = np.abs(np.diff(f, axis=0))                          # d[i] = change from frame i to i + 1
    cd = _cells(d)                                          # per cell
    gd = d.mean(axis=(1, 2))                                # whole picture
    gmax = d.max(axis=(1, 2))
    skip = _skip_mask(n, fps, list(windows) + [(c - 1 / fps, c + 1 / fps) for c in cuts])
    if not cuts:                                            # no film: a frame that changes nearly everywhere is a cut
        for i in np.where((cd > POP).mean(axis=(1, 2)) > 0.6)[0]:
            skip[max(0, i - 1):i + 3] = True
    out = []
    # pops: a cell changes a lot in one step, and is calm in the two steps before and after
    for i in range(2, n - 3):
        if skip[i] or skip[i + 1]:
            continue
        big = cd[i] > POP
        if not big.any():
            continue
        calm = CALM * POP
        # a thing moving fast crosses cells in one frame too: it is a pop only when the cells around were calm
        # the frame before (nothing arrived from next door)
        near = _dilate(cd[i - 1]) < calm
        step = big & near & (cd[i - 1] < calm) & (cd[i - 2] < calm) & (cd[i + 1] < calm) & (cd[i + 2] < calm)
        blip = big & near & (cd[i + 1] > POP) & (_dilate(_cells(np.abs(f[i + 2] - f[i])[None])[0]) < calm) & \
            (cd[i - 1] < calm)
        for kind, m in (('pop', step), ('pop', blip)):
            if m.any():
                ys, xs = np.where(m)
                what = 'changes in one frame and holds (no ease)' if m is step else 'flashes for one frame'
                out.append(((i + 1) / fps, kind, f'{what}, {len(ys)} cell{"s" if len(ys) > 1 else ""} '
                            f'around x={int((xs.mean() + .5) / GW * 100)}% y={int((ys.mean() + .5) / GH * 100)}%'))
    # jumps: the whole picture moves far more in one frame than around it
    for i in range(3, n - 4):
        if skip[i] or skip[i + 1]:
            continue
        around = np.median(np.r_[gd[max(0, i - 6):i - 1], gd[i + 2:i + 7]])
        if gd[i] > JUMP_MIN and gd[i] > JUMP * max(around, 0.5):
            out.append(((i + 1) / fps, 'jump', f'the picture changes {gd[i]:.0f} grey levels in one frame '
                        f'({gd[i] / max(around, 0.5):.0f}x the frames around it)'))
    # frozen stretches
    hold = _skip_mask(n, fps, holds)
    i = 0
    while i < n - 1:
        if gmax[i] <= FROZEN and not hold[i]:
            j = i
            while j < n - 1 and gmax[j] <= FROZEN and not hold[j]:
                j += 1
            if (j - i) / fps > FROZEN_MAX:
                out.append((i / fps, 'frozen', f'nothing changes for {(j - i) / fps:.1f} s (to {j / fps:.2f}s)'))
            i = j
        i += 1
    # dips: the brightness leaves its neighbourhood for a moment and comes back
    lum = f.mean(axis=(1, 2))
    k = max(3, int(fps / 3))
    at_cuts = sorted(int(np.ceil(c * fps - 1e-3)) for c in cuts)      # the first frame of each shot
    for i in range(k, n - k):
        if skip[i]:
            continue
        a = max([c for c in at_cuts if c <= i] + [i - k])    # its own shot only: across a cut the light is another scene's
        b = min([c for c in at_cuts if c > i] + [i + k + 1])
        if i - 1 <= a or b <= i + 2:
            continue
        before, after = lum[max(a, i - k):i - 1].mean(), lum[i + 2:min(b, i + k + 1)].mean()
        ref = (before + after) / 2
        if abs(before - after) < 0.25 * DIP * max(ref, 8) and abs(lum[i] - ref) > DIP * max(ref, 8) and \
                abs(lum[i] - ref) > 6:
            out.append((i / fps, 'dip', f'the brightness goes from {ref:.0f} to {lum[i]:.0f} and back'))
    return _merge(out)


def _merge(found, gap=0.25):
    """one line per kind and moment: findings of the same kind closer than `gap` s are one"""
    found.sort()
    out = []
    for t, kind, why in found:
        if out and out[-1][1] == kind and t - out[-1][0] < gap:
            continue
        out.append((t, kind, why))
    return out


# ---------- sound ----------
def _pcm(path, sr=8000, start=0.0, skip=0.0, dur=None):
    """mono float samples of an audio file (or a film's sound) at `sr`, placed `start` s in and `skip` s trimmed"""
    cmd = ['ffmpeg', '-v', 'error']
    if skip:
        cmd += ['-ss', str(skip)]
    cmd += ['-i', path, '-vn', '-ac', '1', '-ar', str(sr)]
    if dur:
        cmd += ['-t', str(dur)]
    cmd += ['-f', 'f32le', '-']
    x = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)
    if start > 0:
        x = np.r_[np.zeros(int(start * sr), np.float32), x]
    return x


def _starts(path):
    """seconds the film's sound stream starts after its picture stream"""
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,start_time', '-of', 'csv=p=0', path],
                       capture_output=True, text=True, check=True).stdout.split()
    st = {}
    for ln in r:
        k, _, v = ln.partition(',')
        try:
            st.setdefault(k, float(v))
        except ValueError:
            pass
    return st.get('audio', 0.0) - st.get('video', 0.0)


def offset(ref, got, sr=8000, at=0.0, span=20.0, search=0.25):
    """how many seconds `got` is late against `ref` in the stretch from `at`, by cross-correlation; and how strongly
    they match (0..1). None when the stretch is silent"""
    a, b = int(at * sr), int((at + span) * sr)
    r, g = ref[a:b], got[max(0, a - int(search * sr)):b + int(search * sr)]
    if len(r) < sr or np.abs(r).max() < 1e-4 or len(g) < len(r):
        return None
    r = (r - r.mean()) / (r.std() + 1e-9)
    g = (g - g.mean()) / (g.std() + 1e-9)
    nfft = 1 << (len(g) + len(r)).bit_length()
    c = np.fft.irfft(np.fft.rfft(g, nfft) * np.conj(np.fft.rfft(r, nfft)), nfft)
    lags = np.r_[np.arange(0, len(g)), np.arange(-len(r) + 1, 0)]
    vals = np.r_[c[:len(g)], c[nfft - len(r) + 1:]]
    i = int(np.argmax(vals))
    lag = lags[i] - (a - max(0, a - int(search * sr)))
    return lag / sr, float(vals[i] / len(r))


def sound(path, m):
    """findings in the sound against the film's song (its first AUDIO entry), or its music bed: [(t, 'sync', why)]"""
    from .render import sounds
    entries = sounds(m)
    tmp = None
    if entries:
        e = entries[0]
        src = os.path.join(m._dir, e['file'])
        if not os.path.exists(src):
            return [(0.0, 'sync', f'the song {e["file"]} is missing: the sound was not checked')]
        ref = _pcm(src, start=e.get('start', 0.0), skip=e.get('skip', 0.0))
    elif getattr(m, 'BED', None):
        from . import music
        o = dict(m.BED) if isinstance(m.BED, dict) else {}
        o.pop('gain', None)
        tmp = tempfile.mkdtemp(prefix='mk_sync_')
        ref = _pcm(music.bed(m.DUR, os.path.join(tmp, 'bed.wav'), **o))
    else:
        return []
    got = _pcm(path)
    lead = _starts(path)                                    # a sound stream that starts after the picture is late
    if lead > 0:
        got = np.r_[np.zeros(int(lead * 8000), np.float32), got]
    elif lead < 0:
        got = got[int(-lead * 8000):]
    out = []
    span = min(20.0, m.DUR / 2)
    for label, at in (('start', 0.0), ('end', max(0.0, m.DUR - span - 0.5))):
        r = offset(ref, got, at=at, span=span)
        if r is None:
            continue
        lag, strength = r
        line = f'the sound is {lag * 1000:+.0f} ms against the song at the {label} (match {strength:.2f})'
        if abs(lag) * 1000 > SYNC_MS or strength < 0.3:
            out.append((at, 'sync', line + (' : too far' if abs(lag) * 1000 > SYNC_MS else ' : they hardly match')))
        else:
            print(f'  sync ok: {line}')
    if tmp:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def check(path, m=None, quiet=False, listed=False):
    """every finding on a rendered film: [(t, kind, why)], printed. m: the loaded film (render.load), for its cuts,
    seams, HOLDS, FORENSICS and song. path None: the film is drawn small instead of read from a file (no sound).
    listed: report the findings the film lists in FORENSICS too"""
    frames, fps = decode(path) if path else drawn(m)
    cuts, windows, holds = [], [], []
    if m is not None:
        seams = getattr(m, '_seams', [])
        seam_cuts = {round(s[2], 3) for s in seams}
        cuts = [s[0] for s in m.SHOTS[1:] if round(s[0], 3) not in seam_cuts]
        cam = getattr(m, 'CAM', None)
        cuts += [c for c in getattr(cam, 'cuts', []) if 0 < c < m.DUR and round(c, 3) not in seam_cuts]
        # a hit is meant to jolt: a camera punch or shake (and the flash that comes with it) is not a finding
        windows += [(pt - 0.1, pt + 0.2) for pt, *_ in getattr(cam, 'punches', [])]
        windows += [(st - 0.05, st + 0.2) for st, *_ in getattr(cam, 'shakes', [])]
        windows += [(s[0], s[1]) for s in seams]
        windows += [] if listed else [(a, b) for a, b, *_ in getattr(m, 'FORENSICS', [])]
        holds = [(a, b) for a, b, *_ in getattr(m, 'HOLDS', [])]
    found = picture(frames, fps, cuts, windows, holds)
    if m is not None and path:
        found += sound(path, m)
    if found or not quiet:
        print(f'FORENSICS {os.path.basename(path or m._dir)}: {len(frames)} frames, {len(found)} finding{"" if len(found) == 1 else "s"}')
        for t, kind, why in found[:80]:
            print(f'  {t:7.2f}s  {kind:7s} {why}')
        if len(found) > 80:
            print(f'  ... and {len(found) - 80} more')
    return found


def _grab(path, t):
    """one frame of the film at t as an (h, w, 3) uint8 RGB array (path None: drawn from the loaded film)"""
    if path is None:
        from . import core as C, render
        return render.frame(max(0.0, np.ceil(t * C.FPS - 1e-3) / C.FPS), 0.5)[..., 2::-1]
    w, h = (int(v) for v in subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                            'stream=width,height', '-of', 'csv=p=0', path], capture_output=True,
                                           text=True, check=True).stdout.strip().split(','))
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{max(0.0, t):.4f}', '-i', path, '-frames:v', '1',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3)


def strip(path, found, out, fps=30.0):
    """the review sheet of the findings: per finding, the frame before, the frame of it and the frame after, at full
    size, cropped round the place it names (the whole frame for a jump, a dip or a sync finding)"""
    import cairo, re
    rows = [f for f in found if f[1] != 'sync'][:60]
    if not rows:
        return None
    cw, ch, pad, lab = 420, 236, 10, 40
    S = cairo.ImageSurface(cairo.FORMAT_RGB24, 3 * (cw + pad) + pad, len(rows) * (ch + lab + pad) + pad)
    ctx = cairo.Context(S)
    ctx.set_source_rgb(0.12, 0.12, 0.14); ctx.paint()
    for r, (t, kind, why) in enumerate(rows):
        y0 = pad + r * (ch + lab + pad)
        mt = re.search(r'x=(\d+)% y=(\d+)%', why)
        for j, dt in enumerate((-1, 0, 1)):
            img = _grab(path, t + (dt - 0.5) / fps)
            h, w = img.shape[:2]
            if mt and kind == 'pop':                        # crop round the cells, at twice the cell size each way
                cx, cy = int(mt.group(1)) / 100 * w, int(mt.group(2)) / 100 * h
                bw, bh = w * 0.3, h * 0.3
                x0, yy0 = int(min(max(0, cx - bw / 2), w - bw)), int(min(max(0, cy - bh / 2), h - bh))
                img = img[yy0:yy0 + int(bh), x0:x0 + int(bw)]
            rgba = np.zeros(img.shape[:2] + (4,), np.uint8)
            rgba[..., 0], rgba[..., 1], rgba[..., 2], rgba[..., 3] = img[..., 2], img[..., 1], img[..., 0], 255
            src = cairo.ImageSurface.create_for_data(bytearray(rgba.tobytes()), cairo.FORMAT_ARGB32, img.shape[1], img.shape[0])
            k = min(cw / img.shape[1], ch / img.shape[0])
            ctx.save(); ctx.translate(pad + j * (cw + pad), y0); ctx.scale(k, k)
            ctx.set_source_surface(src, 0, 0); ctx.get_source().set_filter(cairo.FILTER_GOOD); ctx.paint(); ctx.restore()
        ctx.set_source_rgb(0.9, 0.9, 0.9); ctx.select_font_face('monospace'); ctx.set_font_size(15)
        ctx.move_to(pad, y0 + ch + 24); ctx.show_text(f'{t:7.2f}s  {kind}: {why}'[:120])
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    S.write_to_png(out)
    return out


def main():
    """the command line: check one rendered film"""
    ap = argparse.ArgumentParser(description='check a rendered film: pops, jumps, freezes, dips and sound sync')
    ap.add_argument('video', nargs='?', help='the rendered film')
    ap.add_argument('--draw', metavar='FILM', help='check a film.py before it is rendered: its frames are drawn small')
    ap.add_argument('--all', action='store_true', help='report the findings listed in the film\'s FORENSICS too')
    ap.add_argument('--strip', help='write a review sheet of the findings (before, at, after, cropped) to this PNG')
    ap.add_argument('--film', help='the film.py it was rendered from (its cuts, seams, HOLDS, FORENSICS and song)')
    a = ap.parse_args()
    if bool(a.video) == bool(a.draw):
        ap.error('give a rendered video, or --draw film.py')
    m = None
    if a.film or a.draw:
        from . import render
        m = render.load(a.draw or a.film)
    found = check(a.video, m, listed=a.all)
    if a.strip and found:
        print(strip(a.video, found, a.strip))
    sys.exit(1 if found else 0)


if __name__ == '__main__':
    main()
