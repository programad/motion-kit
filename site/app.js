// The demo gallery: reads demos.json (hand-written) and styles.json (made from styles/*/style.md by
// tools/build_site.py), and draws filters, cards and the style list. No framework, no build step.
const REPO = 'https://github.com/programad/motion-kit';
const state = { style: 'all', sit: 'all', kind: 'all' };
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

function readHash() {
  const h = new URLSearchParams(location.hash.slice(1));
  for (const k of Object.keys(state)) state[k] = h.get(k) || 'all';
}
function writeHash() {
  const h = new URLSearchParams();
  for (const [k, v] of Object.entries(state)) if (v !== 'all') h.set(k, v);
  const s = h.toString();
  history.replaceState(null, '', s ? '#' + s : location.pathname);
}

function chips(box, key, options) {
  box.replaceChildren(...options.map(o => el('button', {
    class: 'chip', type: 'button', 'aria-pressed': String(state[key] === o.id),
    onclick: () => { state[key] = o.id; writeHash(); render(); },
  }, o.name, o.soon ? el('span', { class: 'soon' }, 'soon') : null)));
}

function matches(d) {
  return (state.style === 'all' || d.style === state.style)
    && (state.sit === 'all' || d.situations.includes(state.sit))
    && (state.kind === 'all' || d.kind === state.kind);
}

function card(d) {
  const st = STYLES.find(s => s.id === d.style);
  const thumb = d.kind === 'video'
    ? el('button', { class: 'thumb', type: 'button', 'aria-label': 'Play ' + d.title, onclick: () => open(d) },
        el('img', { src: posterUrl(d), alt: '', loading: 'lazy' }), el('span', { class: 'play' }),
        d.length ? el('span', { class: 'badge' }, d.length) : null)
    : el('button', { class: 'thumb still', type: 'button', 'aria-label': 'Open ' + d.title, onclick: () => open(d) },
        el('img', { src: d.image, alt: d.title, loading: 'lazy' }), el('span', { class: 'badge' }, 'still'));
  return el('article', { class: 'card' }, thumb,
    el('div', { class: 'body' },
      el('h3', {}, d.title),
      el('p', {}, d.blurb),
      el('div', { class: 'tags' },
        st ? el('span', { class: 'tag look' }, st.name) : null,
        d.situations.map(id => el('span', { class: 'tag' }, (SITS.find(s => s.id === id) || { name: id }).name))),
      d.source ? el('a', { class: 'src', href: srcUrl(d.source) }, 'How it is made') : null));
}

function emptyCard() {
  const st = STYLES.find(s => s.id === state.style);
  if (st && st.status !== 'ready') {
    return el('div', { class: 'empty' },
      el('h3', {}, st.status === 'built' ? `${st.name}: built, no film yet` : `${st.name}: a recipe, no film yet`),
      st.preview && st.preview.startsWith('docs/img/style-')
        ? el('img', { class: 'sample', src: 'img/docs/' + st.preview.split('/').pop(), alt: st.name + ': sample sheet' }) : null,
      el('p', {}, st.about || ''),
      el('p', {}, 'Good for: ' + st.good_for),
      el('a', { href: srcUrl(st.source) }, st.status === 'built' ? 'How it is drawn' : 'Read the recipe'));
  }
  return el('div', { class: 'empty' }, el('h3', {}, 'Nothing here yet'),
    el('p', {}, 'No demo matches all three filters. Try another one.'));
}

function render() {
  const readyFirst = [...STYLES].sort((a, b) => (a.status === 'ready' ? 0 : 1) - (b.status === 'ready' ? 0 : 1));
  chips(document.getElementById('f-style'), 'style',
    [{ id: 'all', name: 'All' }, ...readyFirst.map(s => ({ id: s.id, name: s.name, soon: s.status !== 'ready' }))]);
  chips(document.getElementById('f-sit'), 'sit', [{ id: 'all', name: 'All' }, ...SITS]);
  chips(document.getElementById('f-kind'), 'kind',
    [{ id: 'all', name: 'Everything' }, { id: 'video', name: 'Moving' }, { id: 'still', name: 'Still' }]);
  const list = DATA.demos.filter(matches);
  const moving = list.filter(d => d.kind === 'video').length;
  document.getElementById('count').textContent =
    `${list.length} demo${list.length === 1 ? '' : 's'}: ${moving} moving, ${list.length - moving} still`;
  document.getElementById('grid').replaceChildren(...(list.length ? list.map(card) : [emptyCard()]));
}

function featured() {
  const d = DATA.demos.find(x => x.featured);
  if (!d) return;
  const box = document.getElementById('featured');
  box.hidden = false;
  box.append(
    el('video', { src: videoUrl(d), poster: posterUrl(d), controls: true, preload: 'none', playsinline: true }),
    el('div', {}, el('p', { class: 'kicker' }, 'Featured'), el('h2', {}, d.title), el('p', {}, d.blurb),
      el('a', { href: srcUrl(d.source) }, 'Read the film’s code')));
}

function styleList() {
  const count = id => DATA.demos.filter(d => d.style === id).length;
  const ready = [...STYLES].sort((a, b) => (a.status === 'ready' ? 0 : 1) - (b.status === 'ready' ? 0 : 1));
  document.getElementById('style-list').replaceChildren(...ready.map(s => el('article', { class: 'style' },
    el('h3', {}, s.name, el('span', { class: 'status ' + s.status }, s.status)),
    s.preview && s.preview.startsWith('docs/img/style-')
      ? el('img', { class: 'sample', src: 'img/docs/' + s.preview.split('/').pop(), loading: 'lazy', alt: s.name + ': sample sheet' }) : null,
    s.about ? el('p', {}, s.about) : null,
    s.mood ? el('p', { class: 'mood' }, s.mood) : null,
    el('p', {}, 'Good for: ' + s.good_for),
    el('div', { class: 'acts' },
      count(s.id) ? el('button', { class: 'linky', type: 'button', onclick: () => {
        Object.assign(state, { style: s.id, sit: 'all', kind: 'all' }); writeHash(); render();
        document.getElementById('demos').scrollIntoView({ behavior: 'smooth' });
      } }, `See ${count(s.id)} demo${count(s.id) === 1 ? '' : 's'}`) : null,
      el('a', { href: srcUrl(s.source) }, s.status === 'recipe' ? 'Read the recipe' : 'How it is drawn')))));
}

const dlg = document.getElementById('viewer');
function open(d) {
  const media = d.kind === 'video'
    ? el('video', { src: videoUrl(d), poster: posterUrl(d), controls: true, autoplay: true, playsinline: true })
    : el('img', { src: d.image, alt: d.title });
  dlg.querySelector('.stage').replaceChildren(media);
  dlg.querySelector('.caption').replaceChildren(el('h3', {}, d.title), el('p', {}, d.blurb, ' ',
    d.source ? el('a', { href: srcUrl(d.source) }, 'How it is made') : null));
  dlg.showModal();
}
function shut() { dlg.querySelector('.stage').replaceChildren(); dlg.close(); }
dlg.addEventListener('click', e => { if (e.target === dlg || e.target.hasAttribute('data-close')) shut(); });
dlg.addEventListener('cancel', e => { e.preventDefault(); shut(); });

Promise.all([fetch('demos.json').then(r => r.json()), fetch('styles.json').then(r => r.json())]).then(([d, s]) => {
  DATA = d;
  STYLES = [...(d.extra_styles || []), ...s];
  SITS = d.situations;
  readHash();
  featured();
  render();
  styleList();
  addEventListener('hashchange', () => { readHash(); render(); });
});
