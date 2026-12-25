// The demo gallery: reads demos.json (hand-written) and styles.json (made from styles/*/style.md by
// tools/build_site.py), and draws the hero reel, the films (player.js), the studies with their filters, and the wall
// of styles. No framework, no build step.
const REPO = 'https://github.com/programad/motion-kit';
const state = { style: 'all', sit: 'all', status: 'all', q: '' };
let DATA, STYLES, SITS;

const el = (tag, attrs = {}, ...kids) => {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === 'class') n.className = v;
    else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
    else if (v !== false && v != null) n.setAttribute(k, v === true ? '' : v);
  }
  for (const kid of kids.flat()) if (kid != null) n.append(kid.nodeType ? kid : document.createTextNode(kid));
  return n;
};
const videoUrl = d => 'video/' + d.video;
const posterUrl = d => 'posters/' + d.id + '.jpg';
const srcUrl = p => `${REPO}/tree/main/${p}`;
// small copies of every picture, made by tools/build_site.py (thumbs/<path with / as __>)
const thumb = p => 'thumbs/' + p.replace(/\//g, '__');
const styleImg = s => (s.preview && s.preview.startsWith('docs/img/')) ? 'img/docs/' + s.preview.split('/').pop() : null;
const styleOf = id => STYLES.find(s => s.id === id);
const sitName = id => (SITS.find(s => s.id === id) || { name: id }).name;
const calm = matchMedia('(prefers-reduced-motion: reduce)');

function readHash() {
  const h = new URLSearchParams(location.hash.slice(1));
  state.style = h.get('style') || 'all';
  state.sit = h.get('sit') || 'all';
}
function writeHash() {
  const h = new URLSearchParams();
  if (state.style !== 'all') h.set('style', state.style);
  if (state.sit !== 'all') h.set('sit', state.sit);
  const s = h.toString();
  history.replaceState(null, '', s ? '#' + s : location.pathname);
}

function chips(box, key, options, after) {
  box.replaceChildren(...options.map(o => el('button', {
    class: 'chip', type: 'button', 'aria-pressed': String(state[key] === o.id),
    onclick: () => { state[key] = o.id; if (key !== 'status') writeHash(); (after || renderStudies)(); },
  }, o.name, o.n != null ? el('span', { class: 'n' }, o.n) : null)));
}

/* ---------- the hero: a muted reel cut from every film ---------- */
function heroReel(films) {
  const a = document.querySelector('.reel-a'), b = document.querySelector('.reel-b');
  const label = document.getElementById('now-playing');
  const clips = films.map(d => ({ d, at: d.reel_at ?? d.poster_at ?? null }));
  let i = 0, front = a, timer = null, running = false;
  const LEN = 5200;

  function cue(v, clip) {
    return new Promise(res => {
      const go = () => {
        const at = clip.at ?? v.duration * 0.35;
        v.currentTime = Math.min(at, Math.max(0, v.duration - 6));
        v.addEventListener('seeked', res, { once: true });
      };
      v.preload = 'auto';
      if (v.dataset.src !== clip.d.video) { v.dataset.src = clip.d.video; v.src = videoUrl(clip.d); }
      if (v.readyState >= 1) go(); else v.addEventListener('loadedmetadata', go, { once: true });
      setTimeout(res, 4000);   // a slow network still moves on
    });
  }
  async function next() {
    if (!running) return;
    const clip = clips[i % clips.length];
    i++;
    const back = front === a ? b : a;
    await cue(back, clip);
    if (!running) return;
    back.play().catch(() => {});
    back.classList.add('on');
    front.classList.remove('on');
    setTimeout(() => front.pause(), 900);
    front = back;
    label.replaceChildren(el('span', { class: 'dot' }), 'Now showing: ', el('b', {}, clip.d.title));
    timer = setTimeout(next, LEN);
  }
  const reel = {
    play() { if (running || calm.matches) return; running = true; front.play().catch(() => {}); next(); },
    pause() { running = false; clearTimeout(timer); a.pause(); b.pause(); },
  };
  Player.quiet.add(reel);
  // the reel only runs while the hero is on screen and no film is playing
  new IntersectionObserver(([e]) => {
    if (e.isIntersecting && !Player.anyPlaying()) reel.play(); else reel.pause();
  }, { threshold: 0.25 }).observe(document.querySelector('.hero'));
  if (calm.matches) { a.poster = posterUrl(films[0]); a.classList.add('on'); }
}

/* ---------- the films ---------- */
const filmPlayers = [];
function films(list) {
  const grid = document.getElementById('film-grid');
  list.forEach((d, n) => {
    const st = styleOf(d.style);
    const p = new Player({
      src: videoUrl(d), poster: posterUrl(d), title: d.title, peekAt: d.poster_at ?? 8,
      onEnded: () => {
        const nx = filmPlayers[(n + 1) % filmPlayers.length];
        const end = p.root.querySelector('.p-end');
        end.querySelector('.p-next')?.remove();
        end.append(el('button', { class: 'p-next', type: 'button', onclick: e => {
          e.stopPropagation(); nx.p.root.closest('.film').scrollIntoView({ behavior: 'smooth', block: 'center' }); nx.p.start();
        } }, 'Next: ', el('b', {}, nx.d.title), ' ›'));
      },
    });
    filmPlayers.push({ d, p });
    grid.append(el('article', { class: 'film reveal' + (n === 0 ? ' big' : ''), id: 'film-' + d.id, 'data-style': d.style },
      p.root,
      el('div', { class: 'film-body' },
        el('div', { class: 'film-meta' },
          d.length ? el('span', { class: 'len' }, d.length) : null,
          st ? el('button', { class: 'tag', type: 'button', title: 'About this look', onclick: () => showStyle(st) }, st.name) : null,
          d.situations.map(id => el('span', { class: 'tag' }, sitName(id)))),
        el('h3', {}, d.title),
        el('p', {}, d.blurb),
        d.source ? el('a', { class: 'src', href: srcUrl(d.source) }, 'Read the film’s code ›') : null)));
  });
  document.getElementById('watch-reel').addEventListener('click', () => {
    const f = filmPlayers.find(x => x.d.featured) || filmPlayers[0];
    f.p.root.closest('.film').scrollIntoView({ behavior: 'smooth', block: 'center' });
    f.p.start();
  });
}

/* ---------- the studies (stills) ---------- */
let shown = [], studiesOpen = false;
const FIRST = 12;
function renderStudies() {
  const stills = DATA.demos.filter(d => d.kind === 'still');
  const withStyle = [...new Set(stills.map(d => d.style))];
  const bySit = id => stills.filter(d => id === 'all' || d.situations.includes(id)).length;
  chips(document.getElementById('f-sit'), 'sit',
    [{ id: 'all', name: 'Everything', n: stills.length },
     ...SITS.filter(s => bySit(s.id)).map(s => ({ id: s.id, name: s.name, n: bySit(s.id) }))]);
  const styleBox = document.getElementById('f-style');
  if (withStyle.length > 1) {
    chips(styleBox, 'style', [{ id: 'all', name: 'Any look' },
      ...withStyle.map(id => ({ id, name: (styleOf(id) || { name: id }).name }))]);
  } else styleBox.replaceChildren();
  shown = stills.filter(d => (state.style === 'all' || d.style === state.style)
    && (state.sit === 'all' || d.situations.includes(state.sit)));
  document.getElementById('count').textContent = `${shown.length} sheet${shown.length === 1 ? '' : 's'}`;
  const cut = studiesOpen ? shown : shown.slice(0, FIRST);
  const more = document.getElementById('more-row');
  more.hidden = cut.length === shown.length;
  more.querySelector('button').textContent = `Show all ${shown.length} sheets`;
  document.getElementById('grid').replaceChildren(...(shown.length ? cut.map((d, i) => el('article', { class: 'card' },
    el('button', { class: 'thumb', type: 'button', 'aria-label': 'Open ' + d.title, onclick: () => lightbox(shown, i) },
      el('img', { src: thumb(d.image), alt: d.title, loading: 'lazy' }), el('span', { class: 'zoom' }, 'Open')),
    el('div', { class: 'body' },
      el('h3', {}, d.title),
      el('p', {}, d.blurb),
      el('div', { class: 'tags' }, d.situations.map(id => el('span', { class: 'tag' }, sitName(id))),
        d.source ? el('a', { class: 'src', href: srcUrl(d.source) }, 'Code ›') : null))))
    : [el('div', { class: 'empty' }, el('h3', {}, 'Nothing here yet'), el('p', {}, 'No sheet matches both filters.'))]));
}

/* ---------- the wall of styles ---------- */
let wall = [];
function renderStyles() {
  const order = { ready: 0, built: 1, recipe: 2 };
  const all = [...STYLES].sort((a, b) => (order[a.status] ?? 3) - (order[b.status] ?? 3) || a.name.localeCompare(b.name));
  const n = st => all.filter(s => s.status === st).length;
  chips(document.getElementById('f-status'), 'status',
    [{ id: 'all', name: 'All', n: all.length }, ...['ready', 'built', 'recipe'].filter(n)
      .map(st => ({ id: st, name: st[0].toUpperCase() + st.slice(1), n: n(st) }))], renderStyles);
  const q = state.q.trim().toLowerCase();
  wall = all.filter(s => (state.status === 'all' || s.status === state.status)
    && (!q || [s.name, s.mood, s.good_for, s.about].join(' ').toLowerCase().includes(q)));
  document.getElementById('styles-title').textContent = `${all.length} looks the kit can draw.`;
  document.getElementById('style-list').replaceChildren(...(wall.length ? wall.map(s => {
    const img = styleImg(s);
    const first = DATA.demos.find(d => d.kind === 'video' && d.style === s.id);
    const films = DATA.demos.filter(d => d.kind === 'video' && d.style === s.id).length;
    return el('button', { class: 'look ' + s.status, type: 'button', onclick: () => showStyle(s) },
      img ? el('img', { src: thumb(img), alt: '', loading: 'lazy' })
        : first ? el('img', { src: posterUrl(first), alt: '', loading: 'lazy' }) : el('span', { class: 'noimg' }),
      el('span', { class: 'look-name' }, s.name,
        el('span', { class: 'status ' + s.status }, s.status === 'ready' && films ? `${films} film${films > 1 ? 's' : ''}` : s.status)),
      s.mood ? el('span', { class: 'look-mood' }, s.mood) : null);
  }) : [el('div', { class: 'empty' }, el('h3', {}, 'No look matches'), el('p', {}, 'Try another word.'))]));
}
function showStyle(s) {
  const i = wall.indexOf(s);
  if (i >= 0) return lightbox(wall.map(styleItem), i);
  lightbox([styleItem(s)], 0);
}
function styleItem(s) {
  const films = DATA.demos.filter(d => d.kind === 'video' && d.style === s.id);
  return {
    title: s.name, image: styleImg(s) || (films[0] ? posterUrl(films[0]) : null), status: s.status,
    blurb: [s.about, s.mood ? `Mood: ${s.mood}.` : '', s.good_for ? `Good for: ${s.good_for}.` : ''].filter(Boolean).join(' '),
    source: s.source, link: s.status === 'recipe' ? 'Read the recipe' : 'How it is drawn',
    films,
  };
}

/* ---------- the picture viewer ---------- */
const dlg = document.getElementById('viewer');
let lb = { items: [], i: 0 };
function lightbox(items, i) {
  lb = { items, i };
  Player.only(null);
  drawLb();
  if (!dlg.open) dlg.showModal();
}
function drawLb() {
  const d = lb.items[lb.i];
  const img = d.image || null;
  const pic = img ? el('img', { src: img, alt: d.title }) : el('p', { class: 'noimg-big' }, 'No sample sheet yet.');
  if (img) pic.addEventListener('click', () => dlg.classList.toggle('zoomed'));
  dlg.classList.remove('zoomed');
  dlg.querySelector('.stage').replaceChildren(pic);
  dlg.querySelector('.caption').replaceChildren(...[
    el('h3', {}, d.title, d.status ? el('span', { class: 'status ' + d.status }, d.status) : null,
      el('span', { class: 'lb-count' }, `${lb.i + 1} / ${lb.items.length}`)),
    el('p', {}, d.blurb, ' ', d.source ? el('a', { href: srcUrl(d.source) }, (d.link || 'How it is made') + ' ›') : null),
    d.films && d.films.length ? el('p', { class: 'lb-films' }, 'Watch: ', d.films.map((f, k) => [k ? ', ' : '',
      el('a', { href: '#film-' + f.id, onclick: e => { e.preventDefault(); shut();
        const fp = filmPlayers.find(x => x.d.id === f.id);
        fp.p.root.closest('.film').scrollIntoView({ behavior: 'smooth', block: 'center' }); fp.p.start(); } }, f.title)])) : null].filter(Boolean));
  const many = lb.items.length > 1;
  dlg.querySelector('.prev').hidden = dlg.querySelector('.next').hidden = !many;
}
const step = k => { lb.i = (lb.i + k + lb.items.length) % lb.items.length; drawLb(); };
function shut() { dlg.close(); dlg.querySelector('.stage').replaceChildren(); }
dlg.querySelector('.prev').addEventListener('click', () => step(-1));
dlg.querySelector('.next').addEventListener('click', () => step(1));
dlg.addEventListener('click', e => { if (e.target === dlg || e.target.closest('[data-close]')) shut(); });
dlg.addEventListener('cancel', e => { e.preventDefault(); shut(); });
dlg.addEventListener('keydown', e => {
  if (e.key === 'ArrowRight') step(1);
  else if (e.key === 'ArrowLeft') step(-1);
});

/* ---------- little things ---------- */
function stats() {
  const films = DATA.demos.filter(d => d.kind === 'video').length;
  const sheets = DATA.demos.length - films;
  const box = document.getElementById('stats');
  const items = [[films, 'films'], [sheets, 'study sheets'], [STYLES.length, 'looks'], [0, 'cameras used']];
  box.replaceChildren(...items.map(([n, label]) => el('div', {}, el('dt', { 'data-n': n }, calm.matches ? n : 0), el('dd', {}, label))));
  if (calm.matches) return;
  const t0 = performance.now();
  const tick = t => {
    const f = Math.min(1, (t - t0) / 1400), e = 1 - Math.pow(1 - f, 3);
    box.querySelectorAll('dt').forEach(dt => { dt.textContent = Math.round(e * +dt.dataset.n); });
    if (f < 1) requestAnimationFrame(tick);
  };
  setTimeout(() => requestAnimationFrame(tick), 500);
}
function reveals() {
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
  }), { rootMargin: '0px 0px -8% 0px' });
  document.querySelectorAll('.reveal').forEach(n => io.observe(n));
}
function nav() {
  const bar = document.querySelector('.nav');
  const on = () => bar.classList.toggle('solid', scrollY > 40);
  addEventListener('scroll', on, { passive: true });
  on();
}

Promise.all([fetch('demos.json').then(r => r.json()), fetch('styles.json').then(r => r.json())]).then(([d, s]) => {
  DATA = d;
  STYLES = [...(d.extra_styles || []), ...s];
  SITS = d.situations;
  readHash();
  const list = d.demos.filter(x => x.kind === 'video').sort((a, b) => (b.featured ? 1 : 0) - (a.featured ? 1 : 0));
  stats();
  films(list);
  heroReel(list);
  renderStudies();
  document.querySelector('#more-row button').addEventListener('click', () => { studiesOpen = true; renderStudies(); });
  renderStyles();
  document.getElementById('style-search').addEventListener('input', e => { state.q = e.target.value; renderStyles(); });
  reveals();
  nav();
  addEventListener('hashchange', () => { readHash(); renderStudies(); });
  if (location.hash.includes('style=') || location.hash.includes('sit='))
    document.getElementById('studies').scrollIntoView();
});
