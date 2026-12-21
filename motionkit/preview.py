"""A quick preview MP4 for someone who cannot open the live preview (live.py): half size, full sound, fades, a player page.

The final render (render.py --out) runs every check, draws 1080p at full quality and checks the file afterwards: it
takes many minutes. A preview skips the checks and the forensics, draws at half size with a fast encoder and keeps
what a reviewer needs: every frame at the film's speed, the whole soundtrack in sync (the same mix as the master),
and the fades. Iterate on previews; render the master once the person has approved the preview.

    python -m motionkit.preview film.py                      # out/preview/<film>/preview.mp4 + preview.html
    python -m motionkit.preview film.py --serve 8765         # and serve the player at http://localhost:8765/
    python -m motionkit.preview film.py --from 40 --to 60    # only a stretch, with its own slice of the sound
    python -m motionkit.preview film.py --fps 15 --scale 0.33  # rougher and faster, for blocking a shot

The player (preview.html, next to the MP4) marks every shot on the seek bar. Keys: Space plays and pauses, arrows
step one frame (Shift: one second), [ and ] jump shots, L loops the current shot, S cycles the speed, M mutes,
?t=12.5 opens at a time. The MP4 alone plays on a phone. A preview is never a delivery: render the master for that.
"""
import argparse, http.server, json, os, re, shutil, subprocess, tempfile, time
from . import core as C
from . import render as R

PRESET, CRF = 'veryfast', 23


def _name(fn):
    n = getattr(fn, '__name__', '') or 'shot'
    return '' if n == '<lambda>' else n


def build(path, out_dir=None, scale=0.5, fps=None, t0=0.0, t1=None, jobs=None):
    """render the preview MP4 and its player page; returns the MP4 path"""
    path = os.path.abspath(path)
    m = R.load(path)
    t1 = m.DUR if t1 is None else min(t1, m.DUR)
    whole = t0 == 0 and t1 == m.DUR
    slug = os.path.basename(os.path.dirname(path)) or 'film'
    out_dir = os.path.abspath(out_dir or os.path.join('out', 'preview', slug))
    os.makedirs(out_dir, exist_ok=True)
    mp4 = os.path.join(out_dir, 'preview.mp4')
    fps = fps or C.FPS
    R.render(path, m, mp4, scale, t0, t1, jobs, fps=fps, crf=CRF, preset=PRESET)
    if not whole:                                   # render() mixes sound only for the whole film: cut its slice here
        tmp = tempfile.mkdtemp(prefix='mkp_', dir=out_dir)
        try:
            audio = R.audio_mix(m, os.path.join(tmp, 'a.m4a'), tmp)
            if audio:
                both = os.path.join(tmp, 'both.mp4')
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', mp4, '-ss', f'{t0:.3f}', '-t', f'{t1 - t0:.3f}', '-i', audio,
                                '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest',
                                '-movflags', '+faststart', both], check=True)
                os.replace(both, mp4)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    fades = R.fades(m)
    if any(fades) and whole:
        R.ends(mp4, *fades, crf=CRF, preset=PRESET)
    shots = [{'t0': round(a - t0, 3), 't1': round(b - t0, 3), 'name': _name(fn)}
             for a, b, fn in m.SHOTS if b > t0 and a < t1]
    shots[0]['t0'], shots[-1]['t1'] = 0.0, round(t1 - t0, 3)
    info = {'title': slug, 'fps': fps, 'from': t0, 'shots': shots, 'fades': list(fades) if any(fades) and whole else None}
    page = _PAGE.replace('/*INFO*/null', json.dumps(info)).replace('<title>Preview</title>', f'<title>{slug} preview</title>')
    with open(os.path.join(out_dir, 'preview.html'), 'w', encoding='utf-8') as f:
        f.write(page)
    return mp4


def byte_range(header, size):
    """(first, last) byte asked for by a Range header ('bytes=0-499', 'bytes=500-', 'bytes=-500': the last 500)"""
    mt = re.match(r'bytes=(\d*)-(\d*)', header or '')
    a, b = mt.groups() if mt else ('', '')
    if not a and b:
        return max(0, size - int(b)), size - 1
    a = min(int(a or 0), max(0, size - 1))
    return a, max(a, min(int(b) if b else size - 1, size - 1))


class _Handler(http.server.SimpleHTTPRequestHandler):
    """static files with byte ranges (a browser needs them to seek in a video) and no caching (a new preview shows)"""

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Accept-Ranges', 'bytes')
        super().end_headers()

    def send_head(self):
        rng = self.headers.get('Range')
        path = self.translate_path(self.path)
        if not rng or not os.path.isfile(path):
            return super().send_head()
        size = os.path.getsize(path)
        a, b = byte_range(rng, size)
        f = open(path, 'rb')
        f.seek(a)
        self.send_response(206)
        self.send_header('Content-Type', self.guess_type(path))
        self.send_header('Content-Range', f'bytes {a}-{b}/{size}')
        self.send_header('Content-Length', str(b - a + 1))
        self.end_headers()
        self._left = b - a + 1
        return f

    def copyfile(self, src, dst):
        left = getattr(self, '_left', None)
        if left is None:
            return super().copyfile(src, dst)
        while left > 0:
            buf = src.read(min(65536, left))
            if not buf:
                break
            dst.write(buf)
            left -= len(buf)
        self._left = None

    def log_message(self, *a):
        pass


def serve(out_dir, port):
    """serve the preview folder on this computer until Ctrl-C"""
    os.chdir(out_dir)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), _Handler)
    print(f'preview: http://localhost:{port}/preview.html   (Ctrl-C stops it)')
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


def main():
    """the command line: build the preview, print where it is, serve it if asked"""
    ap = argparse.ArgumentParser(description='a quick preview of a motionkit film, before the final render')
    ap.add_argument('film')
    ap.add_argument('--out', help='folder for preview.mp4 and preview.html (default out/preview/<film folder>)')
    ap.add_argument('--scale', type=float, default=0.5, help='picture size against 1080p (default 0.5: 960x540)')
    ap.add_argument('--fps', type=int, help=f'frames a second (default the film\'s {C.FPS}; 15 is rougher and twice as fast)')
    ap.add_argument('--from', dest='t0', type=float, default=0.0)
    ap.add_argument('--to', dest='t1', type=float)
    ap.add_argument('--jobs', type=int)
    ap.add_argument('--serve', type=int, metavar='PORT', help='serve the player on this port afterwards')
    a = ap.parse_args()
    t = time.time()
    mp4 = build(a.film, a.out, a.scale, a.fps, a.t0, a.t1, a.jobs)
    print(f'{mp4}  {os.path.getsize(mp4) / 1024 / 1024:.1f} MiB  in {time.time() - t:.0f}s  (a preview: not checked, never a delivery)')
    print(os.path.join(os.path.dirname(mp4), 'preview.html'))
    if a.serve:
        serve(os.path.dirname(mp4), a.serve)


_PAGE = r"""<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Preview</title>
<style>
  html, body { margin: 0; height: 100%; background: #111; color: #eee; font: 13px/1.3 system-ui, sans-serif; }
  body { display: flex; flex-direction: column; }
  #wrap { flex: 1 1 auto; min-height: 0; display: flex; align-items: center; justify-content: center; }
  video { max-width: 100%; max-height: 100%; background: #000; }
  #bar { flex: none; background: #222; padding: 6px 10px 8px; }
  #seek { position: relative; height: 22px; background: #333; border-radius: 5px; cursor: pointer; touch-action: none; }
  .sc { position: absolute; top: 0; bottom: 0; border-left: 1px solid #fff4; font-size: 10px; line-height: 22px; padding-left: 3px;
        color: #fff8; overflow: hidden; white-space: nowrap; box-sizing: border-box; }
  .sc.cur { color: #fc6; background: #fc62; }
  #head { position: absolute; top: -3px; bottom: -3px; width: 2px; margin-left: -1px; background: #fc6; pointer-events: none; }
  #row { display: flex; gap: 6px; align-items: center; margin-top: 6px; flex-wrap: wrap; }
  button { background: #333; color: #eee; border: 0; border-radius: 6px; padding: 5px 9px; cursor: pointer; font: inherit; }
  button.on { background: #fc6; color: #111; }
  #time { font-variant-numeric: tabular-nums; margin-left: auto; opacity: .8; }
</style></head><body>
<div id="wrap"><video id="v" src="preview.mp4" playsinline preload="auto"></video></div>
<div id="bar"><div id="seek"><div id="head"></div></div>
<div id="row"><button id="play" title="Space">Play</button><button id="prev" title="[">&#9664; shot</button>
<button id="next" title="]">shot &#9654;</button><button id="loop" title="L">Loop shot</button>
<button id="speed" title="S">1&times;</button><button id="mute" title="M">Sound on</button>
<span id="shot"></span><span id="time"></span></div></div>
<script>
const INFO = /*INFO*/null;
const v = document.getElementById('v'), seek = document.getElementById('seek'), head = document.getElementById('head');
const $ = id => document.getElementById(id), shots = INFO.shots, end = shots[shots.length - 1].t1, fps = INFO.fps;
let loop = null;
shots.forEach((s, i) => { const d = document.createElement('div'); d.className = 'sc'; d.textContent = (i + 1) + (s.name ? ' ' + s.name : '');
  d.style.left = (100 * s.t0 / end) + '%'; d.style.width = (100 * (s.t1 - s.t0) / end) + '%'; seek.appendChild(d); s.el = d; });
const at = t => shots.findIndex(s => t >= s.t0 && t < s.t1) < 0 ? shots.length - 1 : shots.findIndex(s => t >= s.t0 && t < s.t1);
const fmt = t => { t += INFO.from; return Math.floor(t / 60) + ':' + (t % 60).toFixed(2).padStart(5, '0'); };
function go(t) { v.currentTime = Math.max(0, Math.min(end - 0.001, t)); }
function tick() {
  const t = v.currentTime, i = at(t);
  if (loop !== null && t >= shots[loop].t1 - 0.02) go(shots[loop].t0);
  head.style.left = (100 * t / end) + '%';
  shots.forEach((s, k) => s.el.classList.toggle('cur', k === i));
  $('shot').textContent = 'shot ' + (i + 1) + '/' + shots.length + (shots[i].name ? ' (' + shots[i].name + ')' : '');
  $('time').textContent = fmt(t) + ' / ' + fmt(end);
  requestAnimationFrame(tick);
}
function toggle() { v.paused ? v.play() : v.pause(); }
v.onplay = () => $('play').textContent = 'Pause'; v.onpause = () => $('play').textContent = 'Play';
function scrub(e) { const r = seek.getBoundingClientRect(); go(end * (e.clientX - r.left) / r.width); }
seek.onpointerdown = e => { scrub(e); seek.setPointerCapture(e.pointerId); seek.onpointermove = scrub; };
seek.onpointerup = () => seek.onpointermove = null;
const jump = d => { const i = Math.max(0, Math.min(shots.length - 1, at(v.currentTime) + d)); go(shots[i].t0); if (loop !== null) loop = i; };
const speeds = [1, 0.5, 0.25];
function speed() { v.playbackRate = speeds[(speeds.indexOf(v.playbackRate) + 1) % 3]; $('speed').textContent = v.playbackRate + '×'; }
function mute() { v.muted = !v.muted; $('mute').textContent = v.muted ? 'Muted' : 'Sound on'; }
function lp() { loop = loop === null ? at(v.currentTime) : null; $('loop').classList.toggle('on', loop !== null); }
$('play').onclick = toggle; $('prev').onclick = () => jump(-1); $('next').onclick = () => jump(1);
$('loop').onclick = lp; $('speed').onclick = speed; $('mute').onclick = mute; v.onclick = toggle;
document.onkeydown = e => {
  const k = e.key, step = e.shiftKey ? 1 : 1 / fps;
  if (k === ' ') toggle(); else if (k === 'ArrowRight') { v.pause(); go(v.currentTime + step); }
  else if (k === 'ArrowLeft') { v.pause(); go(v.currentTime - step); } else if (k === '[' || k === ',') jump(-1);
  else if (k === ']' || k === '.') jump(1); else if (k === 'l' || k === 'L') lp(); else if (k === 's' || k === 'S') speed();
  else if (k === 'm' || k === 'M') mute(); else return;
  e.preventDefault();
};
const q = new URLSearchParams(location.search).get('t');
v.onloadedmetadata = () => { if (q) go(parseFloat(q) - INFO.from); };
requestAnimationFrame(tick);
</script></body></html>
"""

if __name__ == '__main__':
    main()
