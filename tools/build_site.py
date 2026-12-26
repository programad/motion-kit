"""Build the demo gallery (GitHub Pages) into one folder, and check it.

    python3 tools/build_site.py                      # check site/demos.json, build _site/
    python3 tools/build_site.py --videos DIR         # also copy the demo videos from DIR and check every one is there
    python3 tools/build_site.py --poster VIDEO OUT   # one poster frame (a jpg) from a demo video

What goes in: site/ (the page, demos.json, sheets), docs/img/ (the README's contact sheets, served as
img/docs/), and styles.json, made here from the front matter of every styles/*/style.md, so a new style shows up
on the site by itself. Every still and style sample also gets a small copy in thumbs/ for the grids. Videos never go into git: they are assets of the `demos` release, and the Pages workflow
downloads them into _site/video/ and takes each one's poster frame (`poster_at` seconds, in demos.json) from the
video itself, so a poster always matches its video (see docs/SITE.md).
"""
import argparse, json, os, re, shutil, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def read_styles():
    """Every styles/<name>/style.md as a dict: its front matter, its first paragraph as `about`, and its path."""
    out = []
    base = os.path.join(ROOT, 'styles')
    for name in sorted(os.listdir(base)):
        path = os.path.join(base, name, 'style.md')
        if not os.path.isfile(path):
            continue
        with open(path, encoding='utf-8') as f:
            text = f.read()
        m = re.match(r'---\n(.*?)\n---\n(.*)', text, re.S)
        if not m:
            sys.exit(f'{path}: no front matter')
        meta = dict(line.split(':', 1) for line in m.group(1).splitlines() if ':' in line)
        meta = {k.strip(): v.strip() for k, v in meta.items()}
        about = m.group(2).strip().split('\n\n')[0].replace('\n', ' ')
        out.append(dict(id=name, name=meta.get('name', name), status=meta.get('status', 'recipe'),
                        good_for=meta.get('good_for', ''), mood=meta.get('mood', ''), about=about,
                        source=f'styles/{name}/style.md', preview=meta.get('preview', '')))
    return out


def check(demos, styles, site, videos=None):
    """Every demo names a known style and situation, and its poster, picture and video exist."""
    errs = []
    style_ids = {s['id'] for s in styles} | {s['id'] for s in demos.get('extra_styles', [])}
    sit_ids = {s['id'] for s in demos['situations']}
    for s in demos.get('extra_styles', []):
        if 'name' not in s or 'title' in s or 'kind' in s:
            errs.append(f'{s.get("id", "?")}: a demo filed under extra_styles (styles have a name; demos go in "demos")')
    seen = set()
    for d in demos['demos']:
        who = d.get('id', '?')
        if who in seen:
            errs.append(f'{who}: id used twice')
        seen.add(who)
        for k in ('id', 'title', 'kind', 'style', 'situations', 'blurb'):
            if k not in d:
                errs.append(f'{who}: no "{k}"')
        if d.get('style') not in style_ids:
            errs.append(f'{who}: unknown style {d.get("style")!r} (styles/ or extra_styles)')
        for s in d.get('situations', []):
            if s not in sit_ids:
                errs.append(f'{who}: unknown situation {s!r}')
        files = [] if d.get('kind') == 'video' else [d.get('image')]
        if d.get('kind') == 'video' and not d.get('video'):
            errs.append(f'{who}: a video demo needs "video" (a file name in the demos release)')
        if d.get('kind') not in ('video', 'still'):
            errs.append(f'{who}: kind must be video or still')
        for f in filter(None, files):
            if not os.path.isfile(os.path.join(site, f)):
                errs.append(f'{who}: {f} is missing')
        if videos and d.get('kind') == 'video' and not os.path.isfile(os.path.join(videos, d['video'])):
            errs.append(f'{who}: video {d["video"]} is not in {videos}')
        if d.get('source') and not os.path.exists(os.path.join(ROOT, d['source'])):
            errs.append(f'{who}: source {d["source"]} does not exist')
    return errs


def poster(video, out, at=None):
    """A 960 px jpg of one frame of a video: at `at` seconds, or a third of the way in (also when `at` is past the end)."""
    dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                         '-of', 'csv=p=0', video]).decode())
    if at is None or at >= dur - 0.1:
        at = dur / 3
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{at:.2f}', '-i', video, '-frames:v', '1',
                    '-vf', 'scale=960:-2', '-q:v', '4', out], check=True)


def thumbs(site, demos, styles, width=640):
    """Small copies (`width` px jpgs) of every still and style sample, as thumbs/<path with / as __>, for the grids."""
    out = os.path.join(site, 'thumbs')
    os.makedirs(out, exist_ok=True)
    pics = [d['image'] for d in demos['demos'] if d.get('kind') == 'still' and d.get('image')]
    pics += ['img/docs/' + s['preview'].split('/')[-1] for s in styles if s.get('preview', '').startswith('docs/img/')]
    have_ffmpeg = shutil.which('ffmpeg')
    for p in sorted(set(pics)):
        src, dst = os.path.join(site, p), os.path.join(out, p.replace('/', '__'))
        if not os.path.isfile(src):
            continue
        if have_ffmpeg:
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', f"scale='min({width},iw)':-2",
                            '-q:v', '5', dst], check=True)
        else:
            shutil.copy(src, dst)
    if not have_ffmpeg:
        print('no ffmpeg: thumbs/ holds full-size copies')


def main():
    """the command line: build the demo site into --out"""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--out', default=os.path.join(ROOT, '_site'))
    ap.add_argument('--videos', help='a folder with the demo videos, copied to video/')
    ap.add_argument('--poster', nargs=2, metavar=('VIDEO', 'OUT'))
    ap.add_argument('--at', type=float, help='with --poster: the second to take')
    a = ap.parse_args()
    if a.poster:
        return poster(a.poster[0], a.poster[1], a.at)
    site = os.path.join(ROOT, 'site')
    demos = json.load(open(os.path.join(site, 'demos.json'), encoding='utf-8'))
    styles = read_styles()
    shutil.rmtree(a.out, ignore_errors=True)
    shutil.copytree(site, a.out)
    shutil.copytree(os.path.join(ROOT, 'docs', 'img'), os.path.join(a.out, 'img', 'docs'))
    json.dump(styles, open(os.path.join(a.out, 'styles.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    open(os.path.join(a.out, '.nojekyll'), 'w').close()
    errs = check(demos, styles, a.out, a.videos)
    if errs:
        sys.exit('site check failed:\n  ' + '\n  '.join(errs))
    thumbs(a.out, demos, styles)
    if a.videos:
        for sub in ('video', 'posters'):
            os.makedirs(os.path.join(a.out, sub), exist_ok=True)
        for d in demos['demos']:
            if d['kind'] == 'video':
                dst = os.path.join(a.out, 'video', d['video'])
                shutil.copy(os.path.join(a.videos, d['video']), dst)
                poster(dst, os.path.join(a.out, 'posters', d['id'] + '.jpg'), d.get('poster_at'))
    n = len(demos['demos'])
    print(f'{a.out}: {n} demos, {len(styles)} styles from styles/, site check clean')


if __name__ == '__main__':
    main()
