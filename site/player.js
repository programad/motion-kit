// The site's video player: our own controls on a plain <video>, and one rule for the whole page:
// only one film plays at a time. Starting a film pauses every other film, every hover preview and the hero reel.
// Hover (mouse only) plays a muted peek from the film's poster frame; a click plays it from the start with sound.
(() => {
  const players = new Set();
  const quiet = new Set();   // other media that must stop when a film starts (the hero reel)

  const fmt = s => {
    if (!isFinite(s)) return '0:00';
    s = Math.max(0, Math.floor(s));
    return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
  };
  const svg = d => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
  const ICON = {
    play: svg('M8 5.5v13l11-6.5z'),
    pause: svg('M7 5h3.5v14H7zM13.5 5H17v14h-3.5z'),
    vol: svg('M4 9.5h3.5L12 5.5v13l-4.5-4H4zM15 8.5a5 5 0 0 1 0 7M17.5 6a8.5 8.5 0 0 1 0 12'),
    mute: svg('M4 9.5h3.5L12 5.5v13l-4.5-4H4zM15.5 9.5l5 5M20.5 9.5l-5 5'),
    full: svg('M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5'),
    replay: svg('M12 5a7 7 0 1 1-7 7h2.2A4.8 4.8 0 1 0 12 7.2V10L7.5 6 12 2z'),
  };
  const finePointer = matchMedia('(hover: hover) and (pointer: fine)');
  const calm = matchMedia('(prefers-reduced-motion: reduce)');

  class Player {
    /** One film: poster, big play button, peek on hover, custom controls. opts: {src, poster, title, peekAt, onEnded} */
    constructor(opts) {
      this.o = opts;
      this.started = false;   // a real play (with sound) has begun
      this.peeking = false;
      const root = this.root = document.createElement('div');
      root.className = 'player';
      root.tabIndex = 0;
      root.setAttribute('role', 'region');
      root.setAttribute('aria-label', 'Video: ' + opts.title);
      root.innerHTML = `
        <video playsinline preload="none"></video>
        <img class="p-poster" alt="" loading="lazy">
        <button class="p-big" type="button" aria-label="Play ${opts.title.replace(/"/g, '&quot;')}">${ICON.play}</button>
        <div class="p-end" hidden><button class="p-replay" type="button">${ICON.replay}<span>Watch again</span></button></div>
        <div class="p-bar">
          <button class="p-btn p-toggle" type="button" aria-label="Play">${ICON.play}</button>
          <span class="p-time">0:00</span>
          <div class="p-track" role="slider" tabindex="0" aria-label="Seek" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0">
            <div class="p-buf"></div><div class="p-fill"></div><div class="p-knob"></div>
          </div>
          <span class="p-dur">0:00</span>
          <button class="p-btn p-mute" type="button" aria-label="Mute">${ICON.vol}</button>
          <input class="p-vol" type="range" min="0" max="1" step="0.05" value="1" aria-label="Volume">
          <button class="p-btn p-full" type="button" aria-label="Full screen">${ICON.full}</button>
        </div>`;
      const $ = s => root.querySelector(s);
      this.v = $('video');
      this.v.src = opts.src;
      this.v.poster = opts.poster;
      $('.p-poster').src = opts.poster;
      this.track = $('.p-track');

      $('.p-big').addEventListener('click', e => { e.stopPropagation(); this.start(); });
      $('.p-replay').addEventListener('click', e => { e.stopPropagation(); this.v.currentTime = 0; this.start(); });
      $('.p-toggle').addEventListener('click', e => { e.stopPropagation(); this.toggle(); });
      this.v.addEventListener('click', () => this.toggle());
      $('.p-mute').addEventListener('click', e => { e.stopPropagation(); this.v.muted = !this.v.muted; });
      $('.p-vol').addEventListener('input', e => { this.v.volume = +e.target.value; this.v.muted = this.v.volume === 0; });
      $('.p-full').addEventListener('click', e => { e.stopPropagation(); this.fullscreen(); });
      root.addEventListener('keydown', e => this.key(e));

      // seeking: drag on the track
      const seekAt = x => {
        const r = this.track.getBoundingClientRect();
        const f = Math.min(1, Math.max(0, (x - r.left) / r.width));
        if (isFinite(this.v.duration)) this.v.currentTime = f * this.v.duration;
        this.paint(f);
      };
      this.track.addEventListener('pointerdown', e => {
        e.stopPropagation();
        if (!this.started) this.start();
        this.track.setPointerCapture(e.pointerId);
        root.classList.add('seeking');
        seekAt(e.clientX);
        const move = ev => seekAt(ev.clientX);
        const up = () => { root.classList.remove('seeking'); this.track.removeEventListener('pointermove', move); };
        this.track.addEventListener('pointermove', move);
        this.track.addEventListener('pointerup', up, { once: true });
        this.track.addEventListener('pointercancel', up, { once: true });
      });

      // the peek: muted, from the poster frame, only with a mouse
      root.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse') this.peek(true); });
      root.addEventListener('pointerleave', e => { if (e.pointerType === 'mouse') this.peek(false); });

      // controls hide while a film plays and the pointer rests
      let idle;
      const wake = () => {
        root.classList.add('awake');
        clearTimeout(idle);
        idle = setTimeout(() => root.classList.remove('awake'), 2200);
      };
      root.addEventListener('pointermove', wake);
      root.addEventListener('focusin', wake);

      const v = this.v;
      v.addEventListener('play', () => {
        if (!this.peeking) Player.only(this);
        this.sync();
      });
      v.addEventListener('pause', () => this.sync());
      v.addEventListener('playing', () => root.classList.remove('loading'));
      v.addEventListener('waiting', () => { if (this.started) root.classList.add('loading'); });
      v.addEventListener('volumechange', () => {
        $('.p-mute').innerHTML = v.muted || v.volume === 0 ? ICON.mute : ICON.vol;
        $('.p-mute').setAttribute('aria-label', v.muted ? 'Unmute' : 'Mute');
        if (!this.peeking) $('.p-vol').value = v.muted ? 0 : v.volume;
      });
      v.addEventListener('loadedmetadata', () => { $('.p-dur').textContent = fmt(v.duration); });
      v.addEventListener('timeupdate', () => {
        if (!this.started) return;
        $('.p-time').textContent = fmt(v.currentTime);
        if (!root.classList.contains('seeking')) this.paint(v.currentTime / v.duration);
      });
      v.addEventListener('progress', () => {
        if (v.buffered.length && isFinite(v.duration))
          $('.p-buf').style.width = (100 * v.buffered.end(v.buffered.length - 1) / v.duration) + '%';
      });
      v.addEventListener('ended', () => {
        if (this.peeking) return;
        root.classList.add('ended');
        $('.p-end').hidden = false;
        if (opts.onEnded) opts.onEnded(this);
      });
      players.add(this);
    }

    paint(f) {
      f = isFinite(f) ? f : 0;
      this.root.querySelector('.p-fill').style.width = (f * 100) + '%';
      this.root.querySelector('.p-knob').style.left = (f * 100) + '%';
      this.track.setAttribute('aria-valuenow', Math.round(f * 100));
    }

    sync() {
      const playing = !this.v.paused && this.started;
      this.root.classList.toggle('playing', playing);
      const t = this.root.querySelector('.p-toggle');
      t.innerHTML = playing ? ICON.pause : ICON.play;
      t.setAttribute('aria-label', playing ? 'Pause' : 'Play');
    }

    /** Play the film from where it is (the start, the first time) with sound. */
    start() {
      const v = this.v;
      if (!this.started) {
        this.started = true;
        this.peeking = false;
        this.root.classList.remove('peek');
        this.root.classList.add('started', 'loading');
        v.currentTime = 0;
        v.muted = false;
        v.volume = +this.root.querySelector('.p-vol').value || 1;
      }
      this.peeking = false;
      this.root.classList.remove('ended');
      this.root.querySelector('.p-end').hidden = true;
      Player.only(this);
      v.play().catch(() => {});
      this.root.focus({ preventScroll: true });
    }

    pause() { if (!this.v.paused) this.v.pause(); }
    toggle() { if (!this.started || this.v.paused) this.start(); else this.v.pause(); }

    /** The muted look inside a film while the mouse is over it, before it is played. */
    peek(on) {
      if (this.started || calm.matches || !finePointer.matches) return;
      const v = this.v;
      clearTimeout(this.peekTimer);
      if (on) {
        this.peekTimer = setTimeout(() => {
          if ([...players].some(p => p.started && !p.v.paused)) return;   // a film is playing: no peeks
          this.peeking = true;
          v.muted = true;
          v.preload = 'auto';
          const go = () => { v.currentTime = this.o.peekAt || 0; v.play().catch(() => {}); };
          if (v.readyState >= 1) go(); else v.addEventListener('loadedmetadata', go, { once: true });
          this.root.classList.add('peek');
        }, 220);
      } else if (this.peeking) {
        this.peeking = false;
        v.pause();
        this.root.classList.remove('peek');
      }
    }

    fullscreen() {
      const r = this.root;
      if (document.fullscreenElement) return document.exitFullscreen();
      if (r.requestFullscreen) r.requestFullscreen().catch(() => {});
      else if (this.v.webkitEnterFullscreen) this.v.webkitEnterFullscreen();   // iPhone
    }

    key(e) {
      if (e.target.matches('input')) return;
      const v = this.v, k = e.key;
      if (k === ' ' || k === 'k') { e.preventDefault(); this.toggle(); }
      else if (k === 'ArrowRight' || k === 'l') { e.preventDefault(); if (!this.started) this.start(); v.currentTime += 5; }
      else if (k === 'ArrowLeft' || k === 'j') { e.preventDefault(); v.currentTime -= 5; }
      else if (k === 'm') v.muted = !v.muted;
      else if (k === 'f') this.fullscreen();
    }

    /** Only `me` plays: every other film pauses, peeks stop, the hero reel stops. */
    static only(me) {
      for (const p of players) if (p !== me) { p.peek(false); p.pause(); }
      for (const q of quiet) q.pause();
    }
    static anyPlaying() { return [...players].some(p => p.started && !p.v.paused); }
  }

  window.Player = Player;
  window.Player.quiet = quiet;
  window.Player.fmt = fmt;
})();
