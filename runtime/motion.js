/* brand-motion engine.
 * Deterministic: every frame is a pure function of time, so render.py can seek to any frame.
 * Exposes window.M (helpers), window.Video (timeline), window.__seek / __timeline / __ready.
 */
(function () {
  const B = window.BRAND || {};
  const MO = B.motion || {};

  // ---------- easing & tween helpers ----------
  const ease = {
    'linear': t => t,
    'out-cubic': t => 1 - Math.pow(1 - t, 3),
    'out-quart': t => 1 - Math.pow(1 - t, 4),
    'out-expo': t => (t >= 1 ? 1 : 1 - Math.pow(2, -10 * t)),
    'in-out-cubic': t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
    'out-back': t => { const c = 1.4; return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); },
  };
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, p) => a + (b - a) * p;

  /** Eased progress 0..1 of an animation that starts at `start` and lasts `dur` seconds. */
  function p(t, start, dur = MO.enter || 0.7, e = MO.ease || 'out-cubic') {
    if (dur <= 0) return t >= start ? 1 : 0;
    return (ease[e] || ease['out-cubic'])(clamp((t - start) / dur));
  }

  /** Standard entrance: fade + rise. Apply to an element at local time t. */
  function enter(el, t, start, opts = {}) {
    const k = p(t, start, opts.dur, opts.ease);
    const rise = opts.rise != null ? opts.rise : (MO.rise != null ? MO.rise : 24);
    el.style.opacity = k;
    el.style.transform = `translateY(${(1 - k) * rise}px)` + (opts.extra || '');
    return k;
  }

  /** Format a number: fmt(-98.2, {decimals:0, suffix:'%', sign:true}) -> "−98%" */
  function fmt(n, o = {}) {
    const d = o.decimals != null ? o.decimals : 0;
    let s = Math.abs(n).toFixed(d);
    if (o.thousands !== false) s = s.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    let sign = '';
    if (n < 0 || (Object.is(n, -0))) sign = '−';
    else if (o.sign && n > 0) sign = '+';
    if (n === 0 && o.signOf != null && o.signOf < 0) sign = '−';
    return (o.prefix || '') + sign + s + (o.suffix || '');
  }

  /** Delay of the i-th sibling. */
  const stagger = (i, step = MO.stagger || 0.09) => i * step;

  // ---------- DOM helpers ----------
  function h(tag, attrs = {}, children = []) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v == null || v === false) continue;
      if (k === 'style' && typeof v === 'object') Object.assign(el.style, v);
      else if (k === 'text') el.textContent = v;
      else if (k === 'html') el.innerHTML = v;
      else el.setAttribute(k, v);
    }
    for (const c of [].concat(children)) if (c != null) el.append(c.nodeType ? c : document.createTextNode(c));
    return el;
  }
  const SVGNS = 'http://www.w3.org/2000/svg';
  function s(tag, attrs = {}, children = []) {
    const el = document.createElementNS(SVGNS, tag);
    for (const [k, v] of Object.entries(attrs || {})) if (v != null) el.setAttribute(k, v);
    for (const c of [].concat(children)) if (c != null) el.append(c);
    return el;
  }
  /** Prepare an SVG path/line/polyline for drawing on; then call draw(el, progress). */
  function prepDraw(el) { const L = el.getTotalLength(); el.style.strokeDasharray = L; el.style.strokeDashoffset = L; el._len = L; return el; }
  function draw(el, k) { if (el._len == null) prepDraw(el); el.style.strokeDashoffset = el._len * (1 - k); }
  /** Point along a path at progress k (for travelling dots). */
  function along(el, k) { const L = el.getTotalLength(); return el.getPointAtLength(L * clamp(k)); }

  // ---------- timeline ----------
  const W = (B.format && B.format.width) || 1920;
  const H = (B.format && B.format.height) || 1080;
  const FPS = (B.format && B.format.fps) || 30;
  const scenes = [];
  let stage;

  function themeFor(i, def) {
    if (def.theme) return def.theme;
    const r = MO.theme_rhythm || 'alternate';
    if (r === 'dark' || r === 'light') return r;
    return i % 2 === 0 ? 'dark' : 'light';
  }

  /**
   * Add a scene. def = { id, dur, theme, build(root, ctx) -> state, update(t, state, ctx) }
   * build() creates DOM once; update() is called for every frame with local time t (seconds).
   */
  function add(def) {
    scenes.push(def);
    return Video;
  }

  function mount() {
    stage = document.getElementById('stage');
    let start = 0;
    scenes.forEach((def, i) => {
      def.index = i;
      def.theme = themeFor(i, def);
      def.dur = def.dur || MO.scene || 3;
      def.start = start; start += def.dur;
      def.root = h('section', { class: 'scene', 'data-theme': def.theme, 'data-id': def.id || ('s' + i) });
      stage.append(def.root);
      def.ctx = { W, H, theme: def.theme, dur: def.dur, brand: B, scene: def };
      def.state = def.build ? def.build(def.root, def.ctx) || {} : {};
    });
    Video.duration = start;
    window.__timeline = {
      fps: FPS, width: W, height: H, duration: start,
      scenes: scenes.map(d => ({ id: d.root.dataset.id, start: d.start, dur: d.dur, theme: d.theme })),
    };
  }

  function seek(T) {
    const tr = MO.transition === 'fade' ? (MO.transition_duration || 0.35) : 0;
    let active = scenes.findIndex(d => T >= d.start && T < d.start + d.dur);
    if (active < 0) active = T < 0 ? 0 : scenes.length - 1;
    scenes.forEach((d, i) => {
      const on = i === active || (tr && i === active + 1 && T > d.start - tr);
      d.root.classList.toggle('on', !!on);
      if (!on) return;
      const local = clamp(T - d.start, 0, d.dur);
      if (i === active + 1) d.root.style.opacity = clamp((T - (d.start - tr)) / tr);
      else d.root.style.opacity = 1;
      if (d.update) d.update(local, d.state, d.ctx);
    });
    Video.time = T;
  }

  function fit() {
    if (document.body.classList.contains('rendering')) { stage.style.transform = ''; return; }
    const sc = Math.min(innerWidth / W, (innerHeight - 44) / H);
    stage.style.transform = `scale(${sc})`;
  }

  function hud() {
    const bar = h('div', { id: 'hud' });
    const play = h('button', { text: 'Pause' });
    const range = h('input', { type: 'range', min: 0, max: Video.duration, step: 1 / FPS, value: 0 });
    const label = h('span', { text: '0.00s' });
    bar.append(play, range, label);
    document.body.append(bar);
    let playing = true, t0 = performance.now(), base = 0;
    play.onclick = () => { playing = !playing; play.textContent = playing ? 'Pause' : 'Play'; base = Video.time; t0 = performance.now(); };
    range.oninput = () => { playing = false; play.textContent = 'Play'; seek(+range.value); label.textContent = (+range.value).toFixed(2) + 's'; };
    addEventListener('keydown', e => { if (e.code === 'Space') { play.onclick(); e.preventDefault(); } });
    (function loop() {
      if (playing) {
        let T = base + (performance.now() - t0) / 1000;
        if (T >= Video.duration) { base = 0; t0 = performance.now(); T = 0; }
        seek(T); range.value = T; label.textContent = T.toFixed(2) + 's / ' + Video.duration.toFixed(2) + 's  ·  ' + (scenes.find(d => T >= d.start && T < d.start + d.dur) || {}).root?.dataset.id;
      }
      requestAnimationFrame(loop);
    })();
  }

  /** Call once after all scenes are added. */
  function start() {
    const q = new URLSearchParams(location.search);
    if (q.has('render')) document.body.classList.add('rendering');
    window.__ready = (document.fonts ? document.fonts.ready : Promise.resolve()).then(() => {
      mount(); fit(); addEventListener('resize', fit);
      if (q.has('render')) { seek(0); return true; }
      if (q.has('t')) { seek(+q.get('t')); return true; }
      hud(); return true;
    });
    window.__seek = seek;
  }

  const Video = { add, start, seek, scenes, duration: 0, time: 0, W, H, FPS };
  window.Video = Video;
  window.M = { ease, clamp, lerp, p, enter, fmt, stagger, h, s, prepDraw, draw, along, B, MO };
})();
