"""The live preview: the film plays in a browser while Python draws its frames on demand. Nothing is rendered or encoded.

    python -m motionkit.live film.py                  # http://localhost:8765/  (opens in seconds: only the sound is mixed)
    python -m motionkit.live film.py --port 8800 --scale 0.33
    python -m motionkit.live film.py --host 0.0.0.0   # also reachable from a phone on the same network

The sound (the same mix as the master, with the film's FADES) is the clock; the page asks this server for the frames
just ahead of it and shows the newest one that is ready. When the frames just ahead are not there yet (a jump to a
section, a heavy stretch) the sound waits, "buffering", until 0.6 s of picture is ready, so the picture never plays
in chunks under the music (owner, 14 Dec: "When I click in a specific section ... the video gets stuck. The music
plays, but the video is not playing smoothly"). Meanwhile the server pre-draws every frame of the film in the
background, from wherever the page is playing onward, and keeps them on disk in ~/.cache/motionkit-live under a key of
the film's and the kit's files, so a restart with nothing changed has every frame at once; once the bar under the
picture says "all drawn" every shot plays at the full frame rate, heavy ones included (owner, 14 Dec: "the preview player is getting stuck ... It is playing the
sound, but not playing smoothly the video"). A frame not drawn yet is drawn on demand by a few workers kept free for
it; the sound keeps playing at its speed, so sync always holds. Pause, and the exact frame is drawn. Save a film file and the page reloads the film by itself, at the same time (R does it too).

Keys: Space plays and pauses, arrows step one frame (Shift: one second), [ and ] jump shots, L loops the current shot,
S cycles the speed (1x, 1/2x, 1/4x), M mutes, R reloads. ?t=12.5 opens at a time.

This is where the film is reviewed and changed. The checks, the master and the forensics come after the person has
approved it here (render.py --out). motionkit.preview writes a small MP4 of the same thing for someone who cannot
open this page (a phone away from this computer).
"""
import argparse, http.server, io, json, math, multiprocessing as mp, os, re, shutil, sys, tempfile, threading, time
from urllib.parse import urlparse, parse_qs
import numpy as np
from . import core as C
from . import render as R

STATE = {}


def _fade(m, t):
    """how much of the picture shows at t under the film's FADES (1 = all of it)"""
    f = getattr(m, 'FADES', None)
    if not f:
        return 1.0
    k = 1.0
    if f[0]:
        k = min(k, t / f[0])
    if f[1]:
        k = min(k, (m.DUR - t) / f[1])
    return max(0.0, min(1.0, k))


def _encode(fr):
    """a BGRA frame as JPEG bytes (Pillow, when installed) or PNG (cairo alone)"""
    try:
        from PIL import Image
        b = io.BytesIO()
        Image.fromarray(np.ascontiguousarray(fr[..., [2, 1, 0]])).save(b, 'JPEG', quality=82)
        return b.getvalue(), 'image/jpeg'
    except ImportError:
        import cairo
        h, w = fr.shape[:2]
        s = cairo.ImageSurface.create_for_data(bytearray(fr.tobytes()), cairo.FORMAT_ARGB32, w, h)
        b = io.BytesIO()
        s.write_to_png(b)
        return b.getvalue(), 'image/png'


def _draw(args):
    """one frame in a worker process (the film is already loaded there: the pool forks after the load)"""
    t, scale = args
    fr = R.frame(t, scale)
    k = _fade(R._film, t)
    if k < 1.0:
        fr = fr.copy()
        fr[..., :3] = (fr[..., :3].astype(np.float32) * k).astype(np.uint8)
    return _encode(fr)


def _fill(version, n, scale, fdir):
    """pre-draw every frame of this version into fdir on the fill workers, a batch at a time, always from where the page
    is playing onward (a jump to the last chorus gets its frames first, not after every frame before it), wrapping round
    to the start; stops when the film reloads"""
    pool = STATE['fill']
    left = set(i for i in range(n) if not os.path.exists(os.path.join(fdir, f'{i:05d}')))
    STATE['ready'] = n - len(left)
    batch = max(4, STATE.get('jobs', 4) * 3)
    try:
        while left:
            if STATE.get('version') != version:
                return
            f = min(max(0, STATE.get('focus', 0)), n - 1)
            todo = [i for i in range(f, n) if i in left][:batch]
            if len(todo) < batch:
                todo += [i for i in range(0, f) if i in left][:batch - len(todo)]
            for i, (body, ctype) in zip(todo, pool.imap(_draw, [(i / C.FPS, scale) for i in todo])):
                if STATE.get('version') != version:
                    return
                left.discard(i)
                if not os.path.exists(os.path.join(fdir, f'{i:05d}')):
                    _put(fdir, i, body, ctype)
    except Exception:
        return                                     # the pool was closed by a reload


def _key(m, scale):
    """what the drawn frames depend on: the kit's code, the film's folder (code, data, sound) and the picture size. Two
    servers, or a restart, with the same key share the frames already drawn"""
    import hashlib
    h = hashlib.sha1(f'{scale}'.encode())
    kit = os.path.dirname(os.path.abspath(__file__))
    files = [os.path.join(kit, f) for f in sorted(os.listdir(kit)) if f.endswith('.py')]
    for root, dirs, fs in os.walk(m._dir):
        dirs[:] = sorted(d for d in dirs if d not in ('out', '__pycache__', '.git'))
        files += [os.path.join(root, f) for f in sorted(fs) if f.endswith(('.py', '.json', '.csv', '.mp3', '.wav', '.m4a', '.ttf', '.otf'))]
    for f in files:
        st = os.stat(f)
        h.update(f'{f}|{st.st_size}|{st.st_mtime_ns}'.encode())
        if f.endswith(('.py', '.json', '.csv')):
            with open(f, 'rb') as fh:
                h.update(fh.read())
    return h.hexdigest()[:16]


CACHE = os.path.join(os.path.expanduser('~'), '.cache', 'motionkit-live')   # drawn frames, kept across restarts
KEEP = 2                                           # versions kept there, newest first (a grainy 3-minute film is about 2.5 GB)


def _frames_dir(m, scale):
    """this film version's frame folder in CACHE (made if new); older versions beyond KEEP are removed"""
    d = os.path.join(CACHE, _key(m, scale))
    os.makedirs(d, exist_ok=True)
    os.utime(d)
    old = sorted((os.path.join(CACHE, x) for x in os.listdir(CACHE)), key=os.path.getmtime, reverse=True)[KEEP:]
    for o in old:
        if o != d and o != STATE.get('fdir'):
            shutil.rmtree(o, ignore_errors=True)
    return d


def _put(fdir, i, body, ctype):
    """keep one drawn frame on disk (written whole, then renamed, so a reader never sees half a file)"""
    f = os.path.join(fdir, f'{i:05d}')
    new = not os.path.exists(f)
    tmp = f + f'.{threading.get_ident()}.part'
    with open(tmp, 'wb') as h:
        h.write(ctype.encode() + b'\n' + body)
    os.replace(tmp, f)
    if new:
        STATE['ready'] = STATE.get('ready', 0) + 1


def _get(fdir, i):
    """a pre-drawn frame (body, ctype), or None"""
    try:
        with open(os.path.join(fdir, f'{i:05d}'), 'rb') as h:
            ctype, body = h.read().split(b'\n', 1)
        return body, ctype.decode()
    except (FileNotFoundError, ValueError):
        return None


def _stamp(m):
    """the newest change to the film's folder (its .py, .json and sound files): a save there reloads the film"""
    newest = 0.0
    for root, dirs, files in os.walk(m._dir):
        dirs[:] = [d for d in dirs if d not in ('out', '__pycache__', '.git')]
        for f in files:
            if f.endswith(('.py', '.json', '.csv', '.mp3', '.wav', '.m4a')):
                newest = max(newest, os.path.getmtime(os.path.join(root, f)))
    return newest


def load(path, jobs):
    """load (or reload) the film, mix its sound with the fades, start the drawing workers"""
    for key in ('pool', 'fill'):
        old = STATE.get(key)
        if old:
            old.terminate()
    here = os.path.dirname(os.path.abspath(path))
    for k, mod in list(sys.modules.items()):      # the film's own helper files (cast.py ...) are read again too
        f = getattr(mod, '__file__', None) or ''
        if f and os.path.abspath(f).startswith(here + os.sep):
            del sys.modules[k]
    m = R.load(path)
    if 'dir' not in STATE:
        STATE['dir'] = tempfile.mkdtemp(prefix='mklive_')
        with open(os.path.join(STATE['dir'], 'pid'), 'w') as h:
            h.write(str(os.getpid()))
    work = STATE['dir']
    audio = os.path.join(work, f'audio-{time.time():.0f}.m4a')
    tmp = tempfile.mkdtemp(dir=work)
    try:
        got = R.audio_mix(m, audio, tmp)
        f = getattr(m, 'FADES', None)
        if got and f:                              # the master gets its fades after the render; the live sound gets them here
            faded = audio[:-4] + '-f.m4a'
            af = [f'afade=t=in:st=0:d={f[0]}'] if f[0] else []
            af += [f'afade=t=out:st={max(0, m.DUR - f[1]):.3f}:d={f[1]}'] if f[1] else []
            if af:
                import subprocess
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', audio, '-af', ','.join(af), '-c:a', 'aac', '-b:a', '192k', faded], check=True)
                os.replace(faded, audio)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    version = STATE.get('version', 0) + 1
    fdir = _frames_dir(m, STATE['scale'])          # frames already drawn for this exact film and kit are reused
    n = int(math.ceil(m.DUR * C.FPS))
    now = max(1, jobs // 4)                        # kept free for the frame the page needs right now
    ctx = mp.get_context('fork')
    STATE.update(m=m, path=path, audio=got and audio, stamp=_stamp(m), version=version, fdir=fdir, ready=0, total=n,
                 pool=ctx.Pool(now), fill=ctx.Pool(max(1, jobs - now)))
    threading.Thread(target=_fill, args=(version, n, STATE['scale'], fdir), daemon=True).start()
    return m


def info():
    """what the page needs: length, frame rate, shots with their names, fades, a version that changes on reload"""
    m = STATE['m']
    shots = [{'t0': a, 't1': b, 'name': (getattr(fn, '__name__', '') or '').replace('<lambda>', '')} for a, b, fn in m.SHOTS]
    return {'title': os.path.basename(m._dir), 'dur': m.DUR, 'fps': C.FPS, 'shots': shots, 'audio': bool(STATE['audio']),
            'version': STATE['version'], 'scale': STATE['scale'], 'jobs': STATE['jobs'],
            'ready': STATE.get('ready', 0), 'total': STATE.get('total', 0)}


class _Handler(http.server.BaseHTTPRequestHandler):
    def _send(self, code, body, ctype, extra=()):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        for k, v in extra:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        try:
            if u.path in ('/', '/index.html'):
                return self._send(200, _PAGE.encode(), 'text/html; charset=utf-8')
            if u.path == '/info':
                return self._send(200, json.dumps(info()).encode(), 'application/json')
            if u.path == '/stamp':                          # the page asks every second; a save reloads the film
                with STATE['lock']:
                    if _stamp(STATE['m']) != STATE['stamp']:
                        print('  film changed: reloading'); load(STATE['path'], STATE['jobs'])
                return self._send(200, str(STATE['version']).encode(), 'text/plain')
            if u.path == '/ready':
                return self._send(200, json.dumps([STATE.get('ready', 0), STATE.get('total', 0)]).encode(), 'application/json')
            if u.path == '/reload':
                with STATE['lock']:
                    load(STATE['path'], STATE['jobs'])
                return self._send(200, str(STATE['version']).encode(), 'text/plain')
            if u.path == '/frame':
                t = min(max(0.0, float(q['t'][0])), STATE['m'].DUR - 1e-3)
                scale = float(q.get('s', [STATE['scale']])[0])
                i = round(t * C.FPS)
                if 'p' in q:                                    # where the page plays: the filler draws from there on
                    STATE['focus'] = int(q['p'][0])
                exact = abs(i / C.FPS - t) < 1e-6 and scale == STATE['scale']
                got = _get(STATE['fdir'], i) if exact else None
                if got is None:
                    fdir = STATE['fdir']
                    got = STATE['pool'].apply_async(_draw, ((t, scale),)).get(timeout=60)
                    if exact and not os.path.exists(os.path.join(fdir, f'{i:05d}')):
                        try:
                            _put(fdir, i, *got)
                        except OSError:
                            pass
                return self._send(200, got[0], got[1])
            if u.path == '/audio' and STATE['audio']:
                return self._file(STATE['audio'], 'audio/mp4')
            self._send(404, b'not found', 'text/plain')
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:                              # a film that fails to draw: the page shows the error
            try:
                self._send(500, f'{type(e).__name__}: {e}'.encode(), 'text/plain')
            except Exception:
                pass

    def _file(self, path, ctype):
        size = os.path.getsize(path)
        rng = re.match(r'bytes=(\d*)-(\d*)', self.headers.get('Range', '') or '')
        a = int(rng.group(1)) if rng and rng.group(1) else 0
        b = min(int(rng.group(2)) if rng and rng.group(2) else size - 1, size - 1)
        with open(path, 'rb') as f:
            f.seek(a)
            body = f.read(b - a + 1)
        extra = [('Accept-Ranges', 'bytes')] + ([('Content-Range', f'bytes {a}-{b}/{size}')] if rng else [])
        self._send(206 if rng else 200, body, ctype, extra)

    def log_message(self, *a):
        pass


def _sweep():
    """remove the work folders (sound, pre-drawn frames: up to a few GB) that earlier servers left behind when they
    were killed instead of stopped with Ctrl-C; a folder whose server is still running is kept"""
    base = tempfile.gettempdir()
    for d in os.listdir(base):
        full = os.path.join(base, d)
        if not d.startswith('mklive_') or not os.path.isdir(full):
            continue
        try:
            pid = int(open(os.path.join(full, 'pid')).read())
            os.kill(pid, 0)
            continue                                   # still serving
        except (FileNotFoundError, ValueError, ProcessLookupError, PermissionError, OSError):
            pass
        shutil.rmtree(full, ignore_errors=True)


def serve(path, port=8765, host='127.0.0.1', scale=0.5, jobs=None):
    """load the film and serve its live preview until Ctrl-C (or a kill: the work folder is removed either way)"""
    import signal
    _sweep()
    main_pid = os.getpid()

    def _term(*a):
        if os.getpid() != main_pid:                    # a drawing worker: just stop
            os._exit(0)
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, _term)
    jobs = jobs or os.cpu_count() or 1
    STATE.update(scale=scale, jobs=jobs, lock=threading.Lock())
    t = time.time()
    try:
        load(os.path.abspath(path), jobs)
        srv = http.server.ThreadingHTTPServer((host, port), _Handler)
        print(f'live preview of {os.path.basename(STATE["m"]._dir)} ready in {time.time() - t:.1f}s: '
              f'http://{"localhost" if host == "127.0.0.1" else host}:{port}/   ({jobs} workers, {scale} of 1080p; Ctrl-C stops it)')
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        if STATE.get('dir'):
            shutil.rmtree(STATE['dir'], ignore_errors=True)
        for key in ('pool', 'fill'):                   # kill the workers outright: Pool.terminate can hang mid-draw
            for w in getattr(STATE.get(key), '_pool', []):
                try:
                    w.kill()
                except Exception:
                    pass


def main():
    """the command line: serve one film's live preview"""
    ap = argparse.ArgumentParser(description='play a motionkit film live in a browser, drawn on demand')
    ap.add_argument('film')
    ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--host', default='127.0.0.1', help='0.0.0.0 to open it from another device on the same network')
    ap.add_argument('--scale', type=float, default=0.5, help='picture size against 1080p (0.33 plays heavy films smoother)')
    ap.add_argument('--jobs', type=int, help='drawing processes (default: every core)')
    a = ap.parse_args()
    serve(a.film, a.port, a.host, a.scale, a.jobs)
    sys.stdout.flush()
    os._exit(0)                                        # the pools' exit hooks can wait on a frame being drawn


_PAGE = r"""<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Live preview</title>
<style>
  html, body { margin: 0; height: 100%; background: #111; color: #eee; font: 13px/1.3 system-ui, sans-serif; }
  body { display: flex; flex-direction: column; }
  #wrap { position: relative; flex: 1 1 auto; min-height: 0; display: flex; align-items: center; justify-content: center; }
  canvas { max-width: 100%; max-height: 100%; background: #000; aspect-ratio: 16 / 9; }
  #err { position: absolute; left: 12px; right: 12px; top: 12px; padding: 8px 12px; background: #a22; border-radius: 6px; white-space: pre-wrap; }
  #err:empty { display: none; }
  #bar { flex: none; background: #222; padding: 6px 10px 8px; }
  #seek { position: relative; height: 22px; background: #333; border-radius: 5px; cursor: pointer; touch-action: none; }
  .sc { position: absolute; top: 0; bottom: 0; border-left: 1px solid #fff4; font-size: 10px; line-height: 22px; padding-left: 3px;
        color: #fff8; overflow: hidden; white-space: nowrap; box-sizing: border-box; }
  .sc.cur { color: #fc6; background: #fc62; }
  #head { position: absolute; top: -3px; bottom: -3px; width: 2px; margin-left: -1px; background: #fc6; pointer-events: none; z-index: 1; }
  #row { display: flex; gap: 6px; align-items: center; margin-top: 6px; flex-wrap: wrap; }
  button { background: #333; color: #eee; border: 0; border-radius: 6px; padding: 5px 9px; cursor: pointer; font: inherit; }
  button.on { background: #fc6; color: #111; }
  #fps { opacity: .6; } #time { font-variant-numeric: tabular-nums; margin-left: auto; opacity: .8; }
</style></head><body>
<div id="wrap"><canvas id="c" width="960" height="540"></canvas><div id="err"></div></div>
<div id="bar"><div id="seek"><div id="head"></div></div>
<div id="row"><button id="play" title="Space">Play</button><button id="prev" title="[">&#9664; shot</button>
<button id="next" title="]">shot &#9654;</button><button id="loop" title="L">Loop shot</button>
<button id="speed" title="S">1&times;</button><button id="mute" title="M">Sound on</button><button id="rl" title="R">Reload</button>
<span id="shot"></span><span id="fps"></span><span id="time"></span></div></div>
<audio id="a" preload="auto"></audio>
<script>
const $ = id => document.getElementById(id), cv = $('c'), cx = cv.getContext('2d'), au = $('a'), seek = $('seek');
let I = null, fps = 30, cache = new Map(), busy = new Set(), playing = false, rate = 1, loop = null, shown = -1;
let clock0 = 0, wall0 = 0, cur = 0, ver = 0, drawn = [], want = -1, ready = [0, 0], stall = false;
const BUF = () => Math.round(fps * 0.6);    // frames held ready ahead before the sound runs (after a jump, or a slow stretch)
const MAXBUSY = () => Math.max(2, (I && I.jobs || 4) * 2);
async function boot(keep) {
  const r = await fetch('/info'); I = await r.json(); fps = I.fps; ver = I.version; document.title = I.title + ' (live)';
  cache.clear(); busy.clear(); shown = -1;
  seek.querySelectorAll('.sc').forEach(e => e.remove());
  I.shots.forEach((s, i) => { const d = document.createElement('div'); d.className = 'sc'; d.textContent = (i + 1) + (s.name ? ' ' + s.name : '');
    d.style.left = (100 * s.t0 / I.dur) + '%'; d.style.width = (100 * (s.t1 - s.t0) / I.dur) + '%'; seek.appendChild(d); s.el = d; });
  const t = keep ? cur : 0;
  if (I.audio) { au.src = '/audio?v=' + ver; au.playbackRate = rate; await new Promise(ok => { au.onloadedmetadata = ok; au.load(); }); }
  go(t); if (playing) start();
}
const clock = () => I.audio ? au.currentTime : (playing && !stall ? clock0 + (performance.now() - wall0) / 1000 * rate : clock0);
const at = t => { const i = I.shots.findIndex(s => t >= s.t0 && t < s.t1); return i < 0 ? I.shots.length - 1 : i; };
const fmt = t => Math.floor(t / 60) + ':' + (t % 60).toFixed(2).padStart(5, '0');
function go(t) { t = Math.max(0, Math.min(I.dur - 1 / fps, t)); if (playing && !ahead(Math.floor(t * fps))) { stall = false; hold(); } clock0 = t; wall0 = performance.now(); if (I.audio) au.currentTime = t; cur = t; want = Math.floor(t * fps); }
function start() { playing = true; stall = false; clock0 = cur; wall0 = performance.now(); if (I.audio) au.play(); $('play').textContent = 'Pause'; }
function stop() { playing = false; stall = false; if (I.audio) au.pause(); clock0 = clock(); $('play').textContent = 'Play'; }
function hold() { if (stall) return; stall = true; clock0 = clock(); if (I.audio) au.pause(); }          // the sound waits for the picture
function resume() { if (!stall) return; stall = false; wall0 = performance.now(); if (I.audio) au.play(); }
function ahead(i) { const n = Math.min(BUF(), Math.ceil(I.dur * fps) - i); for (let k = 0; k < n; k++) if (!cache.has(i + k)) return false; return true; }
function get(i) {
  if (i < 0 || i >= Math.ceil(I.dur * fps) || cache.has(i) || busy.has(i)) return;
  busy.add(i); const v = ver;
  fetch('/frame?t=' + (i / fps) + '&v=' + v + '&p=' + Math.floor(cur * fps)).then(async r => {
    if (!r.ok) { $('err').textContent = await r.text(); throw 0; }
    $('err').textContent = ''; const b = await createImageBitmap(await r.blob()); if (v === ver) cache.set(i, b);
  }).catch(() => {}).finally(() => busy.delete(i));
}
function tick() {
  if (I) {
    let t = clock();
    if (playing && t >= I.dur - 1 / fps) { stop(); t = I.dur - 1 / fps; }
    if (loop !== null && playing && t >= I.shots[loop].t1 - 0.02) { go(I.shots[loop].t0); t = cur; }
    cur = t; const i = Math.floor(t * fps);
    if (playing) { for (let k = 0; k < fps * 1.5 && busy.size < MAXBUSY(); k++) get(i + k); }
    else get(i);
    if (playing) { if (stall) { if (ahead(i)) resume(); } else if (!cache.has(i) && !(shown >= i - 2 && shown <= i)) hold(); }   // buffer instead of stuttering under the music
    let best = -1; for (let k = i; k >= i - fps && best < 0; k--) if (cache.has(k)) best = k;
    if (best >= 0 && best !== shown) {
      const b = cache.get(best); if (cv.width !== b.width) { cv.width = b.width; cv.height = b.height; }
      cx.drawImage(b, 0, 0); shown = best; drawn.push(performance.now());
    }
    for (const k of cache.keys()) if (k < i - fps * 2 || k > i + fps * 4) { cache.get(k).close(); cache.delete(k); }
    drawn = drawn.filter(w => w > performance.now() - 1000);
    $('fps').textContent = (stall ? 'buffering… ' : playing ? drawn.length + ' of ' + fps + ' fps' : '') +
      (ready[1] && ready[0] < ready[1] ? '  · pre-drawing ' + Math.floor(100 * ready[0] / ready[1]) + '% (plays smoothly once all drawn)' : (ready[1] ? '  · all drawn' : ''));
    $('head').style.left = (100 * t / I.dur) + '%';
    const s = at(t); I.shots.forEach((x, k) => x.el.classList.toggle('cur', k === s));
    $('shot').textContent = 'shot ' + (s + 1) + '/' + I.shots.length + (I.shots[s].name ? ' (' + I.shots[s].name + ')' : '');
    $('time').textContent = fmt(t) + ' / ' + fmt(I.dur);
  }
  requestAnimationFrame(tick);
}
const toggle = () => playing ? stop() : start();
function scrub(e) { const r = seek.getBoundingClientRect(); go(I.dur * (e.clientX - r.left) / r.width); }
seek.onpointerdown = e => { scrub(e); seek.setPointerCapture(e.pointerId); seek.onpointermove = scrub; };
seek.onpointerup = () => seek.onpointermove = null;
const jump = d => { const s = Math.max(0, Math.min(I.shots.length - 1, at(cur) + d)); go(I.shots[s].t0); if (loop !== null) loop = s; };
function speed() { rate = [1, 0.5, 0.25][([1, 0.5, 0.25].indexOf(rate) + 1) % 3]; clock0 = clock(); wall0 = performance.now(); au.playbackRate = rate; $('speed').textContent = rate + '×'; }
function mute() { au.muted = !au.muted; $('mute').textContent = au.muted ? 'Muted' : 'Sound on'; }
function lp() { loop = loop === null ? at(cur) : null; $('loop').classList.toggle('on', loop !== null); }
async function reload() { await fetch('/reload'); await boot(true); }
$('play').onclick = toggle; $('prev').onclick = () => jump(-1); $('next').onclick = () => jump(1); $('rl').onclick = reload;
$('loop').onclick = lp; $('speed').onclick = speed; $('mute').onclick = mute; cv.onclick = toggle;
document.onkeydown = e => {
  const k = e.key, st = e.shiftKey ? 1 : 1 / fps;
  if (k === ' ') toggle(); else if (k === 'ArrowRight') { stop(); go(cur + st); } else if (k === 'ArrowLeft') { stop(); go(cur - st); }
  else if (k === '[' || k === ',') jump(-1); else if (k === ']' || k === '.') jump(1); else if (k === 'l' || k === 'L') lp();
  else if (k === 's' || k === 'S') speed(); else if (k === 'm' || k === 'M') mute(); else if (k === 'r' || k === 'R') reload(); else return;
  e.preventDefault();
};
setInterval(async () => { try { const v = +(await (await fetch('/stamp')).text()); if (I && v !== ver) await boot(true);
  ready = await (await fetch('/ready')).json(); } catch (e) {} }, 1000);
boot(false).then(() => { const q = new URLSearchParams(location.search).get('t'); if (q) go(parseFloat(q)); });
requestAnimationFrame(tick);
</script></body></html>
"""

if __name__ == '__main__':
    main()
