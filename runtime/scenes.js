/* brand-motion scene library.
 * Each function takes plain data and returns a scene definition for Video.add().
 * Durations are computed from the animation plus the brand's hold time unless `dur` is given.
 * See references/scenes.md for every option.
 */
(function () {
  const { p, enter, fmt, stagger, h, s, draw, prepDraw, along, clamp, lerp, B, MO } = window.M;
  const SZ = (B.type && B.type.sizes) || { hero: 220, h1: 128, h2: 60, body: 34, label: 17 };
  const MG = (B.layout && B.layout.margin) || 96;
  const ENTER = MO.enter || 0.7, ST = MO.stagger || 0.09, HOLD = MO.hold || 0.8;
  const W = Video.W, H = Video.H;

  const durFor = (o, animEnd) => o.dur || Math.max(MO.scene || 3, animEnd + HOLD + 0.4);
  const color = c => ({ accent: 'var(--accent)', neutral: 'var(--neutral)', muted: 'var(--muted)', fg: 'var(--fg)', line: 'var(--line)' }[c] || c);
  const num = (o, v) => fmt(v, { decimals: o.decimals, prefix: o.prefix, suffix: o.suffix, sign: o.sign });

  function wordmark(size = 48) {
    if (B.logo) return h('img', { src: B.logo, style: { height: size * 1.1 + 'px', display: 'block' } });
    return h('div', { class: 'display', style: { fontSize: size + 'px', fontWeight: 600, letterSpacing: '-0.03em', display: 'flex', alignItems: 'center', gap: size * 0.28 + 'px' } }, [
      h('span', { style: { width: size * 0.42 + 'px', height: size * 0.42 + 'px', background: 'var(--accent)', display: 'inline-block', borderRadius: 'var(--radius-sm)' } }),
      B.wordmark || B.name || 'brand',
    ]);
  }

  function titleEl(root, text, top) {
    const el = h('div', { class: 'display h2 title-pos', text });
    if (top != null) el.style.top = top + 'px';
    root.append(el); return el;
  }
  function cornerLogo(root, o) {
    if (!o.corner_logo) return null;
    const el = h('div', { class: 'abs', style: { right: MG + 'px', top: MG * 0.8 + 'px' } }, [wordmark(SZ.label * 2)]);
    root.append(el); return el;
  }
  function indexTag(root, idx) {
    if (idx == null) return null;
    const box = h('div', { class: 'label box', text: String(idx).padStart(2, '0') });
    const rule = h('div', { class: 'rule' });
    const el = h('div', { class: 'index-tag' }, [box, rule]);
    root.append(el); return { el, box, rule };
  }
  function animIndex(tag, t, at = 0.05) {
    if (!tag) return;
    tag.box.style.opacity = p(t, at, 0.4);
    tag.rule.style.transform = `scaleX(${p(t, at + 0.15, 0.6)})`;
  }

  // ------------------------------------------------------------------ title
  /** Big headline lines. {lines:[..], accent:[lineIndex..], kicker, align:'center'|'top', size:'h1'|'h2'|'hero'} */
  function title(o) {
    const lines = o.lines || [o.text];
    const size = o.size || 'h1';
    const end = 0.1 + stagger(lines.length - 1, ST * 2.5) + ENTER;
    return {
      id: o.id, theme: o.theme, dur: durFor(o, end),
      build(root) {
        const wrap = h('div', { class: 'abs', style: { left: MG + 'px', right: MG + 'px' } });
        if (o.align === 'top') wrap.style.top = MG * 0.8 + 'px'; else { wrap.style.top = '50%'; wrap.style.transform = 'translateY(-55%)'; }
        const kick = o.kicker ? h('div', { class: 'label', text: o.kicker, style: { marginBottom: '28px' } }) : null;
        if (kick) wrap.append(kick);
        const els = lines.map((l, i) => h('div', { class: `display ${size}` + ((o.accent || []).includes(i) ? ' accent' : ''), text: l }));
        wrap.append(...els); root.append(wrap);
        return { els, kick, idx: indexTag(root, o.index), corner: cornerLogo(root, o) };
      },
      update(t, st) {
        animIndex(st.idx, t);
        if (st.kick) enter(st.kick, t, 0);
        st.els.forEach((el, i) => enter(el, t, 0.1 + stagger(i, ST * 2.5)));
        if (st.corner) st.corner.style.opacity = p(t, 0.2, 0.6);
      },
    };
  }

  // ---------------------------------------------------------------- section
  /** Chapter card. {index:'02', title, motif:{count, fill} | {groups:[8,6,14]}} */
  function section(o) {
    const m = o.motif;
    const nSq = m ? (m.groups ? m.groups.reduce((a, b) => a + b, 0) : m.count || 24) : 0;
    const sqStep = 0.025;
    const end = Math.max(0.3 + ENTER, m ? 0.6 + nSq * sqStep + 0.3 : 0);
    return {
      id: o.id, theme: o.theme, dur: durFor(o, end),
      build(root) {
        const idx = indexTag(root, o.index);
        const t = h('div', { class: 'display h1 abs', text: o.title, style: { left: MG + 'px', right: MG + 'px', top: H * 0.40 + 'px', transform: 'translateY(-50%)' } });
        root.append(t);
        let sq = [];
        if (m) {
          const row = h('div', { class: 'abs', style: { left: MG + 'px', right: MG + 'px', top: H * 0.66 + 'px', display: 'flex', gap: '10px', alignItems: 'center' } });
          const groups = m.groups || [nSq];
          const avail = W - 2 * MG - (groups.length - 1) * 40;
          const size = Math.min(34, avail / nSq - 10);
          let k = 0;
          groups.forEach((g, gi) => {
            if (gi) row.append(h('div', { style: { width: 30 + 'px' } }));
            for (let i = 0; i < g; i++, k++) {
              const filled = m.groups ? true : k < (m.fill != null ? m.fill : nSq);
              const el = h('div', { style: { width: size + 'px', height: size + 'px', borderRadius: (B.layout && B.layout.motif === 'dot') ? '50%' : 'var(--radius-sm)', background: filled ? (m.groups ? (gi === (m.accent_group ?? -1) ? 'var(--accent)' : 'var(--fg)') : 'var(--accent)') : 'var(--line)' } });
              row.append(el); sq.push(el);
            }
          });
          root.append(row);
        }
        return { idx, t, sq };
      },
      update(t, st) {
        animIndex(st.idx, t);
        enter(st.t, t, 0.15, { extra: ' translateY(-50%)' });
        st.sq.forEach((el, i) => { const k = p(t, 0.6 + i * sqStep, 0.3); el.style.opacity = k; el.style.transform = `scale(${lerp(0.6, 1, k)})`; });
      },
    };
  }

  // ------------------------------------------------------------------- stat
  /** Hero number. {index, value, prefix, suffix, decimals, sign, from, label, bar:0..1} */
  function stat(o) {
    const countDur = o.count_dur || 1.4;
    const end = 0.2 + countDur + 0.3;
    return {
      id: o.id, theme: o.theme, dur: durFor(o, end),
      build(root) {
        const idx = indexTag(root, o.index);
        const n = h('div', { class: 'display hero accent abs', style: { left: MG - SZ.hero * 0.04 + 'px', top: H * 0.27 + 'px', fontVariantNumeric: 'tabular-nums' } });
        const lab = h('div', { class: 'display h2 abs', text: o.label || '', style: { left: MG + 'px', right: MG + 'px', top: H * 0.27 + SZ.hero * 1.08 + 'px' } });
        root.append(n, lab);
        let fill, track;
        if (o.bar != null) {
          track = h('div', { class: 'bar', style: { left: MG + 'px', width: W - 2 * MG + 'px', top: H * 0.27 + SZ.hero * 1.08 + SZ.h2 * 1.9 + 'px', height: '14px', background: 'var(--line)' } });
          fill = h('div', { class: 'bar', style: { left: MG + 'px', width: (W - 2 * MG) * Math.max(o.bar, 0.006) + 'px', top: track.style.top, height: '14px', background: 'var(--accent)' } });
          root.append(track, fill);
        }
        return { idx, n, lab, fill, track, corner: cornerLogo(root, o) };
      },
      update(t, st) {
        animIndex(st.idx, t);
        const k = p(t, 0.2, countDur, 'out-quart');
        st.n.style.opacity = p(t, 0.1, 0.3);
        st.n.textContent = num(o, lerp(o.from || 0, o.value, k));
        enter(st.lab, t, 0.45);
        if (st.track) { st.track.style.transform = `scaleX(${p(t, 0.3, 0.8)})`; st.fill.style.transform = `scaleX(${p(t, 0.6, countDur)})`; }
        if (st.corner) st.corner.style.opacity = p(t, 0.2, 0.6);
      },
    };
  }

  // ------------------------------------------------------------------- bars
  /** Horizontal bar comparison.
   * {title, max:100, suffix:'%', axis:[0,25,50,75,100], footnote,
   *  rows:[{label, sub, value, color:'neutral'|'accent', delta:'−78%', note:'...', at:seconds}]} */
  function bars(o) {
    const rows = o.rows;
    const grow = 0.9;
    const ats = rows.map((r, i) => r.at != null ? r.at : 0.5 + i * 0.55);
    const end = Math.max(...ats) + grow + 0.4;
    return {
      id: o.id, theme: o.theme, dur: durFor(o, end),
      build(root) {
        const tl = titleEl(root, o.title || '');
        const x0 = MG + (o.label_width || 520), x1 = W - MG;
        const areaTop = MG * 0.8 + SZ.h2 * 2.6, areaH = H - areaTop - MG * 1.8;
        const rowH = Math.min(170, areaH / Math.max(rows.length, 3));
        const top = areaTop + Math.max(0, (areaH - rowH * rows.length) / 2 - 20);
        const max = o.max || Math.max(...rows.map(r => r.value));
        const gridEls = [];
        (o.axis || []).forEach(v => {
          const x = lerp(x0, x1, v / max);
          const ln = h('div', { class: 'vline', style: { left: x + 'px', top: top - 20 + 'px', height: rows.length * rowH + 20 + 'px', opacity: 0.6 } });
          const lb = h('div', { class: 'label abs', text: fmt(v, { suffix: o.suffix }), style: { left: x + 'px', top: top + rows.length * rowH + 12 + 'px', transform: 'translateX(-50%)' } });
          root.append(ln, lb); gridEls.push(ln, lb);
        });
        const R = rows.map((r, i) => {
          const y = top + i * rowH;
          const label = h('div', { class: 'abs', style: { left: MG + 'px', top: y + rowH * 0.18 + 'px' } }, [
            h('div', { class: 'display body', text: r.label }),
            r.sub ? h('div', { class: 'label', text: r.sub, style: { marginTop: '4px' } }) : null,
          ]);
          const bh = Math.min(64, rowH * 0.48);
          const wFull = (x1 - x0) * (r.value / max);
          const bar = h('div', { class: 'bar', style: { left: x0 + 'px', top: y + rowH * 0.18 + 'px', height: bh + 'px', width: Math.max(wFull, 6) + 'px', background: color(r.color || (r.highlight ? 'accent' : 'neutral')) } });
          const inside = r.value / max > 0.8;
          const val = h('div', { class: 'display abs', style: { fontSize: SZ.body * 1.05 + 'px', top: y + rowH * 0.18 + bh / 2 + 'px', transform: 'translateY(-50%)', whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums', color: inside ? 'var(--bg)' : 'var(--fg)' } });
          const delta = r.delta ? h('span', { class: 'accent', text: '  ' + r.delta, style: { whiteSpace: 'pre' } }) : null;
          const note = r.note ? h('div', { class: 'label abs', text: r.note, style: { left: x0 + 'px', top: y + rowH * 0.18 + bh + 10 + 'px' } }) : null;
          root.append(label, bar, val); if (note) root.append(note);
          return { r, label, bar, val, delta, note, wFull: Math.max(wFull, 6), x0, inside, x1 };
        });
        const foot = o.footnote ? h('div', { class: 'label abs', text: o.footnote, style: { left: MG + 'px', bottom: MG * 0.7 + 'px' } }) : null;
        if (foot) root.append(foot);
        return { tl, R, gridEls, foot, corner: cornerLogo(root, o) };
      },
      update(t, st) {
        enter(st.tl, t, 0);
        st.gridEls.forEach(el => (el.style.opacity = 0.6 * p(t, 0.2, 0.6)));
        st.R.forEach((R, i) => {
          const at = ats[i];
          enter(R.label, t, at - 0.2);
          const k = p(t, at, grow, 'out-quart');
          R.bar.style.transform = `scaleX(${k})`;
          R.bar.style.opacity = p(t, at - 0.1, 0.2);
          const v = R.r.value * k;
          R.val.textContent = num(o, v);
          if (R.delta) { R.val.append(R.delta); R.delta.style.opacity = p(t, at + grow * 0.7, 0.4); }
          if (R.inside) { R.val.style.left = R.x0 + R.wFull * k - 24 + 'px'; R.val.style.transform = 'translate(-100%,-50%)'; }
          else R.val.style.left = R.x0 + R.wFull * k + 22 + 'px';
          R.val.style.opacity = p(t, at, 0.3);
          if (R.note) enter(R.note, t, at + grow * 0.6);
        });
        if (st.foot) st.foot.style.opacity = p(t, 0.8, 0.6);
        if (st.corner) st.corner.style.opacity = p(t, 0.2, 0.6);
      },
    };
  }

  // ---------------------------------------------------------------- columns
  /** Grouped vertical bars.
   * {title, caption, max:100, suffix:'%', series:[{label, color}],
   *  groups:[{label, sub, values:[..], delta:'−39%'}], value_series: index whose values get labels (default last),
   *  footnote: {value:'−22% to −39%', text:'cheaper per pass'} | 'text'} */
  function columns(o) {
    const G = o.groups, S = o.series || [{ label: 'Before', color: 'neutral' }, { label: 'After', color: 'accent' }];
    const vs = o.value_series != null ? o.value_series : S.length - 1;
    const grow = 0.9;
    const at = (gi, si) => 0.6 + gi * 0.28 + si * 0.12;
    const end = at(G.length - 1, S.length - 1) + grow + 0.4;
    return {
      id: o.id, theme: o.theme, dur: durFor(o, end),
      build(root) {
        const tl = titleEl(root, o.title || '');
        const capY = MG * 0.8 + SZ.h2 * 1.6;
        const cap = o.caption ? h('div', { class: 'label abs', text: o.caption, style: { left: MG + 'px', top: capY + 'px' } }) : null;
        const legend = h('div', { class: 'abs mono', style: { right: MG + 'px', top: capY + 'px', display: 'flex', gap: '28px' } },
          S.map(se => h('span', { style: { display: 'flex', alignItems: 'center', gap: '10px' } }, [h('span', { style: { width: '14px', height: '14px', background: color(se.color), display: 'inline-block' } }), se.label])));
        if (cap) root.append(cap); root.append(legend);
        const cx0 = MG + 70, cx1 = W - MG, cy0 = capY + 110, cy1 = H - MG * 1.6;
        const max = o.max || Math.max(...G.flatMap(g => g.values));
        const grid = [0, 0.5, 1].map(f => {
          const y = lerp(cy1, cy0, f);
          const ln = h('div', { class: 'hline', style: { left: cx0 + 'px', width: cx1 - cx0 + 'px', top: y + 'px', opacity: 0.7 } });
          const lb = h('div', { class: 'label abs', text: fmt(max * f, { suffix: o.suffix }), style: { left: MG + 'px', top: y - 10 + 'px' } });
          root.append(ln, lb); return [ln, lb];
        }).flat();
        const gw = (cx1 - cx0) / G.length, bw = Math.min(120, gw * 0.62 / S.length);
        const B2 = [];
        G.forEach((g, gi) => {
          const gx = cx0 + gw * gi + gw / 2 - (bw * S.length + 8 * (S.length - 1)) / 2;
          g.values.forEach((v, si) => {
            const hgt = (cy1 - cy0) * (v / max);
            const el = h('div', { class: 'vbar', style: { left: gx + si * (bw + 8) + 'px', width: bw + 'px', top: cy1 - hgt + 'px', height: hgt + 'px', background: color(S[si].color) } });
            root.append(el);
            let lab = null;
            if (si === vs) {
              lab = h('div', { class: 'abs', style: { left: gx + si * (bw + 8) + bw / 2 + 'px', top: cy1 - hgt - 14 + 'px', transform: 'translate(-50%,-100%)', textAlign: 'center' } }, [
                h('div', { class: 'display', style: { fontSize: SZ.body * 0.95 + 'px', fontVariantNumeric: 'tabular-nums' } }),
                g.delta ? h('div', { class: 'label accent', text: g.delta, style: { color: 'var(--accent)' } }) : null,
              ]);
              root.append(lab);
            }
            B2.push({ el, lab, v, gi, si });
          });
          const gl = h('div', { class: 'label abs', style: { left: cx0 + gw * gi + gw / 2 + 'px', top: cy1 + 16 + 'px', transform: 'translateX(-50%)', textAlign: 'center', color: 'var(--fg)' } }, [g.label, g.sub ? h('div', { class: 'label', text: g.sub, style: { fontSize: SZ.label * 0.8 + 'px' } }) : null]);
          root.append(gl); B2.push({ gl, gi });
        });
        let foot = null;
        if (o.footnote) {
          const f = typeof o.footnote === 'string' ? { text: o.footnote } : o.footnote;
          foot = h('div', { class: 'abs', style: { left: MG + 'px', bottom: MG * 0.55 + 'px', display: 'flex', alignItems: 'baseline', gap: '18px' } }, [
            f.value ? h('span', { class: 'display accent', text: f.value, style: { fontSize: SZ.body * 1.1 + 'px' } }) : null,
            h('span', { class: 'label', text: f.text }),
          ]);
          root.append(foot);
        }
        return { tl, cap, legend, grid, B2, foot, corner: cornerLogo(root, o) };
      },
      update(t, st) {
        enter(st.tl, t, 0);
        if (st.cap) st.cap.style.opacity = p(t, 0.2, 0.5);
        st.legend.style.opacity = p(t, 0.3, 0.5);
        st.grid.forEach(el => (el.style.opacity = 0.7 * p(t, 0.3, 0.6)));
        st.B2.forEach(b => {
          if (b.gl) { b.gl.style.opacity = p(t, at(b.gi, 0) - 0.2, 0.4); return; }
          const k = p(t, at(b.gi, b.si), grow, 'out-quart');
          b.el.style.transform = `scaleY(${k})`;
          if (b.lab) {
            b.lab.style.opacity = p(t, at(b.gi, b.si) + 0.2, 0.4);
            b.lab.style.marginTop = (1 - k) * parseFloat(b.el.style.height) + 'px';
            b.lab.firstChild.textContent = num(o, b.v * k);
          }
        });
        if (st.foot) enter(st.foot, t, end - 0.5);
        if (st.corner) st.corner.style.opacity = p(t, 0.2, 0.6);
      },
    };
  }

  // ------------------------------------------------------------------- flow
  /** Router / pipeline diagram: source -> hub -> branches with values.
   * {title, source:{label}, hub:{label, sub, glyph}, branches:[{label, sub, value, prefix, suffix, highlight}],
   *  values_at: seconds when branch values count up (default after lines draw)} */
  function flow(o) {
    const N = o.branches.length;
    const lineEnd = 1.9;
    const vAt = o.values_at != null ? o.values_at : lineEnd + 0.1;
    const end = vAt + 1.2;
    return {
      id: o.id, theme: o.theme, dur: durFor(o, end),
      build(root) {
        const tl = titleEl(root, o.title || '');
        const cy = H * 0.56, srcX = MG + 40, hubX = MG + 420, trunkX = hubX + 230, panelX = W * 0.5, panelW = W - MG - panelX;
        const span = Math.min(200, (H * 0.62) / N);
        const ys = o.branches.map((_, i) => cy + (i - (N - 1) / 2) * span);
        const svg = s('svg', { width: W, height: H, class: 'abs', style: 'left:0;top:0' });
        const st = 'stroke:var(--line);stroke-width:2;fill:none';
        const l1 = s('path', { d: `M${srcX + 50} ${cy} H${hubX - 46}`, style: st });
        const l2 = s('path', { d: `M${hubX + 46} ${cy} H${trunkX}`, style: st });
        const brs = ys.map(y => s('path', { d: `M${trunkX} ${cy} V${y} H${panelX - 10}`, style: st }));
        svg.append(l1, l2, ...brs);
        // source doc icon
        const doc = s('g', {}, [s('rect', { x: srcX - 34, y: cy - 42, width: 68, height: 84, rx: 3, style: 'fill:none;stroke:var(--muted);stroke-width:2' }),
          ...[0, 1, 2, 3].map(i => s('line', { x1: srcX - 18, x2: srcX + 18 - (i === 3 ? 12 : 0), y1: cy - 20 + i * 14, y2: cy - 20 + i * 14, style: 'stroke:var(--muted);stroke-width:2' }))]);
        const hub = s('g', {}, [s('rect', { x: hubX - 46, y: cy - 46, width: 92, height: 92, rx: 3, style: 'fill:var(--panel);stroke:var(--line);stroke-width:2' })]);
        const mk = () => s('rect', { width: 14, height: 14, x: -7, y: -7, style: 'fill:var(--accent)' });
        const dot = mk(), dots = o.fan === 'all' ? o.branches.map(mk) : [];   // fan:'all' sends a packet down every branch
        svg.append(doc, hub, dot, ...dots); root.append(svg);
        const hubGlyph = h('div', { class: 'abs', style: { left: hubX + 'px', top: cy + 'px', transform: 'translate(-50%,-50%)' } }, [o.hub && o.hub.glyph ? h('div', { class: 'display accent', text: o.hub.glyph, style: { fontSize: '48px' } }) : h('div', { style: { width: '26px', height: '26px', background: 'var(--accent)' } })]);
        const srcL = h('div', { class: 'label abs', text: (o.source && o.source.label) || 'Input', style: { left: srcX + 'px', top: cy + 62 + 'px', transform: 'translateX(-50%)', whiteSpace: 'nowrap' } });
        const hubL = h('div', { class: 'label abs', style: { left: hubX + 'px', top: cy + 62 + 'px', transform: 'translateX(-50%)', textAlign: 'center', whiteSpace: 'nowrap' } }, [(o.hub && o.hub.label) || '', o.hub && o.hub.sub ? h('div', { text: o.hub.sub, style: { fontSize: SZ.label * 0.8 + 'px' } }) : null]);
        root.append(hubGlyph, srcL, hubL);
        const vmax = Math.max(...o.branches.map(b => b.value || 0), 1);
        const panels = o.branches.map((b, i) => {
          const ph = Math.min(118, span - 18);
          const el = h('div', { class: 'abs panel', style: { left: panelX + 'px', top: ys[i] - ph / 2 + 'px', width: panelW + 'px', height: ph + 'px' } });
          const lab = h('div', { class: 'abs', style: { left: '28px', top: ph * 0.2 + 'px' } }, [h('div', { class: 'display', text: b.label, style: { fontSize: SZ.body * 0.9 + 'px' } }), b.sub ? h('div', { class: 'label', text: b.sub, style: { fontSize: SZ.label * 0.85 + 'px', marginTop: '4px' } }) : null]);
          const val = h('div', { class: 'display abs', style: { right: '28px', top: '50%', transform: 'translateY(-50%)', fontSize: SZ.h2 * 0.8 + 'px', fontVariantNumeric: 'tabular-nums', color: b.highlight ? 'var(--accent)' : 'var(--fg)' } });
          const meter = h('div', { class: 'bar', style: { left: '28px', bottom: '10px', height: '4px', width: (panelW * 0.35) * ((b.value || 0) / vmax) + 'px', background: 'var(--accent)' } });
          el.append(lab, val, meter); root.append(el);
          return { el, val, meter, b };
        });
        [l1, l2, ...brs].forEach(prepDraw);
        return { tl, l1, l2, brs, doc, hub, hubGlyph, srcL, hubL, dot, dots, panels, corner: cornerLogo(root, o) };
      },
      update(t, st) {
        enter(st.tl, t, 0);
        st.doc.style.opacity = p(t, 0.2, 0.4); st.srcL.style.opacity = p(t, 0.3, 0.4);
        draw(st.l1, p(t, 0.45, 0.5));
        st.hub.style.opacity = p(t, 0.8, 0.3); st.hubGlyph.style.opacity = p(t, 0.85, 0.3); st.hubL.style.opacity = p(t, 0.9, 0.4);
        draw(st.l2, p(t, 1.0, 0.3));
        st.brs.forEach((b, i) => draw(b, p(t, 1.2 + i * 0.1, 0.6)));
        st.panels.forEach((P, i) => {
          enter(P.el, t, 1.5 + i * 0.1, { rise: 12 });
          const k = p(t, vAt + i * 0.08, 1.0, 'out-quart');
          P.val.textContent = P.b.value != null ? num({ ...o, ...P.b }, P.b.value * k) : '';
          P.meter.style.transform = `scaleX(${k})`;
        });
        // travelling packet: source -> hub -> highlighted (or first) branch, or every branch with fan:'all'; loops while scene holds
        const hi = Math.max(0, o.branches.findIndex(b => b.highlight));
        const t0 = 1.9, cyc = ((t - t0) % 1.8 + 1.8) % 1.8, show = t > t0;
        const fade = show ? (cyc > 1.55 ? (1.8 - cyc) / 0.25 : 1) : 0;
        let pt;
        if (cyc < 0.6) pt = along(st.l1, cyc / 0.6);
        else if (cyc < 0.8) pt = along(st.l2, (cyc - 0.6) / 0.2);
        else pt = along(st.brs[hi], Math.min(1, (cyc - 0.8) / 0.8));
        st.dot.setAttribute('transform', `translate(${pt.x},${pt.y})`);
        st.dot.style.opacity = st.dots.length && cyc >= 0.8 ? 0 : fade;
        st.dots.forEach((d, i) => {
          const q = along(st.brs[i], Math.min(1, (cyc - 0.8) / 0.8));
          d.setAttribute('transform', `translate(${q.x},${q.y})`);
          d.style.opacity = cyc >= 0.8 ? fade : 0;
        });
        if (st.corner) st.corner.style.opacity = p(t, 0.2, 0.6);
      },
    };
  }

  // ------------------------------------------------------------------ cycle
  /** A loop of 3–6 steps around a hub; a packet circles `laps` times, then leaves along the exit.
   * With an exit, the loop starts centered and pans aside to make room for the exit panel.
   * {title, hub:{label, sub, glyph}, steps:[{label, sub}], exit:{label, sub, from: stepIndex}, laps:2, lap:1.6} */
  function cycle(o) {
    const N = o.steps.length;
    const ex = o.exit || null;
    const e = ex ? (ex.from != null ? ex.from : N - 1) : 0;   // exit step sits at 3 o'clock
    const laps = o.laps != null ? o.laps : 2, lap = o.lap || 1.6;
    const nodeAt = i => 0.75 + i * ST * 2;
    const t0 = nodeAt(N - 1) + 0.5;                          // packet starts once every step is in
    const ringT = (laps + ((e - 0) % N + N) % N / N) * lap;  // full laps, then on to the exit step
    const exitT = 0.6, panT = 0.9;
    const t1 = t0 + ringT, tx = t1 + panT - 0.1;           // loop done -> pan -> exit
    const end = t1 + (ex ? panT + exitT + 0.5 : 0);
    return {
      id: o.id, theme: o.theme, dur: durFor(o, end),
      build(root) {
        const tl = titleEl(root, o.title || '');
        const R = Math.min(250, H * 0.24), cy = H * 0.56;
        const cx = ex ? MG + 290 + R : W / 2;                     // final position; with an exit it starts at W/2
        const ang = i => ((i - e) / N) * Math.PI * 2;              // clockwise on screen, exit step at angle 0
        const pt = i => ({ x: cx + R * Math.cos(ang(i)), y: cy + R * Math.sin(ang(i)) });
        const a0 = pt(0), aH = { x: 2 * cx - a0.x, y: 2 * cy - a0.y };
        const svg = s('svg', { width: W, height: H, class: 'abs', style: 'left:0;top:0' });
        const ring = s('path', { d: `M${a0.x} ${a0.y} A${R} ${R} 0 1 1 ${aH.x} ${aH.y} A${R} ${R} 0 1 1 ${a0.x} ${a0.y}`, style: 'stroke:var(--neutral);stroke-width:3;fill:none' });
        const g = s('g', {}); svg.append(g);                       // everything that pans
        g.append(ring);
        // chevrons midway between steps show the direction of travel
        const chevs = o.steps.map((_, i) => {
          const a = ang(i) + Math.PI / N, x = cx + R * Math.cos(a), y = cy + R * Math.sin(a), deg = (a * 180) / Math.PI + 90;  // tangent, clockwise
          return s('path', { d: 'M-6 -11 L6 0 L-6 11', transform: `translate(${x},${y}) rotate(${deg})`, style: 'stroke:var(--muted);stroke-width:3;fill:none;stroke-linecap:round;stroke-linejoin:round' });
        });
        g.append(...chevs);
        let exitLine = null, panelX = 0;
        if (ex) {
          const pe = pt(e); panelX = cx + R + 330;   // room for the exit step's label above the line
          exitLine = s('path', { d: `M${pe.x + 24} ${pe.y} H${panelX - 16}`, style: 'stroke:var(--accent);stroke-width:3;fill:none' });
          svg.append(exitLine);
        }
        const nodes = o.steps.map((_, i) => { const q = pt(i); return s('circle', { cx: q.x, cy: q.y, r: 16, style: 'fill:var(--bg);stroke:var(--fg);stroke-width:3' }); });
        const dot = s('circle', { r: 12, style: 'fill:var(--accent)' });
        g.append(...nodes, dot); root.append(svg);
        const pan = h('div', { class: 'abs', style: { left: 0, top: 0, width: W + 'px', height: H + 'px' } }); root.append(pan);
        // hub in the middle
        const hubBox = h('div', { class: 'abs panel', style: { left: cx - 52 + 'px', top: cy - 74 + 'px', width: '104px', height: '104px', display: 'flex', alignItems: 'center', justifyContent: 'center' } },
          [o.hub && o.hub.glyph ? h('div', { class: 'display accent', text: o.hub.glyph, style: { fontSize: '52px' } }) : h('div', { style: { width: '28px', height: '28px', background: 'var(--accent)' } })]);
        const hubL = h('div', { class: 'label abs', style: { left: cx + 'px', top: cy + 46 + 'px', transform: 'translateX(-50%)', textAlign: 'center', whiteSpace: 'nowrap' } },
          [(o.hub && o.hub.label) || '', o.hub && o.hub.sub ? h('div', { text: o.hub.sub, style: { fontSize: SZ.label * 0.8 + 'px', marginTop: '4px' } }) : null]);
        pan.append(hubBox, hubL);
        // step labels sit outside the ring; the exit step's label goes above it to leave the exit line clear
        const labels = o.steps.map((stp, i) => {
          const a = ang(i), q = pt(i), c = Math.cos(a), sn = Math.sin(a), off = 38;
          const style = { whiteSpace: 'nowrap' };
          if (ex && i === e) Object.assign(style, { left: q.x + 6 + 'px', top: q.y - 34 + 'px', transform: 'translateY(-100%)' });
          else if (c > 0.5) Object.assign(style, { left: q.x + off + 'px', top: q.y + 'px', transform: 'translateY(-50%)' });
          else if (c < -0.5) Object.assign(style, { left: q.x - off + 'px', top: q.y + 'px', transform: 'translate(-100%,-50%)', textAlign: 'right' });
          else Object.assign(style, { left: q.x + 'px', top: q.y + (sn < 0 ? -off : off) + 'px', transform: sn < 0 ? 'translate(-50%,-100%)' : 'translateX(-50%)', textAlign: 'center' });
          const el = h('div', { class: 'abs', style }, [
            h('div', { class: 'display', text: stp.label, style: { fontSize: SZ.body * 1.15 + 'px' } }),
            stp.sub ? h('div', { class: 'label', text: stp.sub, style: { fontSize: SZ.label * 0.85 + 'px', marginTop: '6px' } }) : null,
          ]);
          const wrap = h('div', { class: 'abs', style: { left: 0, top: 0 } }, [el]);
          pan.append(wrap); return wrap;
        });
        let panel = null;
        if (ex) {
          const ph = 130, pe = pt(e);
          panel = h('div', { class: 'abs panel', style: { left: panelX + 'px', top: pe.y - ph / 2 + 'px', width: W - MG - panelX + 'px', height: ph + 'px' } }, [
            h('div', { class: 'abs', style: { left: '36px', top: '50%', transform: 'translateY(-50%)' } }, [
              h('div', { class: 'display', text: ex.label || '', style: { fontSize: SZ.h2 + 'px' } }),
              ex.sub ? h('div', { class: 'label', text: ex.sub, style: { marginTop: '8px' } }) : null,
            ]),
          ]);
          root.append(panel);
        }
        prepDraw(ring); if (exitLine) prepDraw(exitLine);
        return { tl, g, pan, dx0: ex ? W / 2 - cx : 0, ring, chevs, nodes, dot, hubBox, hubL, labels, exitLine, panel, corner: cornerLogo(root, o) };
      },
      update(t, st) {
        enter(st.tl, t, 0);
        draw(st.ring, p(t, 0.3, 1.1, 'in-out-cubic'));
        st.chevs.forEach((c, i) => (c.style.opacity = p(t, 1.0 + i * 0.05, 0.4)));
        st.hubBox.style.opacity = p(t, 0.5, 0.4); st.hubL.style.opacity = p(t, 0.6, 0.4);
        // ring progress of the packet, in steps travelled from step 0
        const sp = t < t0 ? -1 : (ex ? Math.min(ringT, t - t0) : t - t0) / lap * N;   // no exit: keeps looping
        st.nodes.forEach((n, i) => {
          const k = p(t, nodeAt(i), 0.5, 'out-back');
          n.style.opacity = p(t, nodeAt(i), 0.2);
          // a node swells briefly as the packet passes it
          let pulse = 0;
          if (sp >= 0) for (let v = i; v <= sp + 0.5; v += N) pulse = Math.max(pulse, 1 - Math.min(1, Math.abs(sp - v) * 2.5));
          n.setAttribute('r', 16 * lerp(0.4, 1, k) * (1 + 0.35 * pulse));
          enter(st.labels[i], t, nodeAt(i) + 0.08, { rise: 16 });
        });
        let q, show = t >= t0;
        const dx = st.dx0 * (1 - p(t, t1, panT, 'in-out-cubic'));
        st.g.setAttribute('transform', `translate(${dx},0)`); st.pan.style.transform = `translateX(${dx}px)`;
        if (t < tx || !st.exitLine) q = along(st.ring, ((sp / N) % 1 + 1) % 1);
        else q = along(st.exitLine, p(t, tx, exitT, 'in-out-cubic'));
        st.dot.setAttribute('cx', q.x); st.dot.setAttribute('cy', q.y);
        st.dot.style.opacity = show ? 1 - (st.exitLine ? p(t, tx + exitT - 0.1, 0.2) : 0) : 0;
        if (st.exitLine) {
          draw(st.exitLine, p(t, tx, exitT, 'in-out-cubic'));
          enter(st.panel, t, tx + exitT * 0.6, { rise: 12 });
        }
        if (st.corner) st.corner.style.opacity = p(t, 0.2, 0.6);
      },
    };
  }

  // ------------------------------------------------------------------ exchange
  /** Back-and-forth between two parties, drawn as a conversation: each party's messages arrive as
   * bubbles on its own side, after a short "typing" indicator. `wait` puts a time-passes pill before a message.
   * {title, parties:[{label, sub, initial}, {label, sub, initial}], messages:[{from: 0|1, label, sub, wait, accent}], step: 1.1} */
  function exchange(o) {
    const msgs = o.messages, stepT = o.step || 1.1, TYPE = 0.55;
    const ats = []; let a = 1.0;
    msgs.forEach(m => { if (m.wait) a += 0.6; ats.push(a + TYPE); a += TYPE + stepT; });
    const end = ats[ats.length - 1] + ENTER;
    return {
      id: o.id, theme: o.theme, dur: durFor(o, end),
      build(root) {
        const tl = titleEl(root, o.title || '');
        const AV = 76, colL = MG + 150, colR = W - MG - 150, maxW = 820;
        const top = MG * 0.8 + SZ.h2 * 2.6;
        const gapB = 26, waitH = 64;
        const bubH = m => (m.sub ? 132 : 100);
        // party avatars, one per side, under the title
        const avatar = (pt, i) => {
          const x = i ? colR : colL;
          const disc = h('div', { class: 'display', text: pt.initial || (pt.label || '?')[0], style: {
            width: AV + 'px', height: AV + 'px', borderRadius: '50%', background: 'var(--panel)', border: '3px solid var(--line)',
            display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: AV * 0.42 + 'px' } });
          const txt = h('div', { style: { textAlign: i ? 'right' : 'left' } }, [
            h('div', { class: 'display', text: pt.label, style: { fontSize: SZ.body * 1.05 + 'px' } }),
            pt.sub ? h('div', { class: 'label', text: pt.sub, style: { fontSize: SZ.label * 0.85 + 'px', marginTop: '4px' } }) : null,
          ]);
          const row = h('div', { style: { display: 'flex', alignItems: 'center', gap: '22px', flexDirection: i ? 'row-reverse' : 'row' } }, [disc, txt]);
          const wrap = h('div', { class: 'abs', style: { top: top + 'px', [i ? 'right' : 'left']: (i ? W - colR : colL) + 'px' } }, [row]);
          root.append(wrap); return wrap;
        };
        const avs = o.parties.map(avatar);
        // total thread height, to centre it in the space below the avatars
        const total = msgs.reduce((acc, m) => acc + bubH(m) + gapB + (m.wait ? waitH : 0), -gapB);
        let y = top + AV + 60 + Math.max(0, (H - MG * 0.6 - (top + AV + 60) - total) / 2);
        const items = msgs.map(m => {
          let wait = null;
          if (m.wait) {
            const pill = h('div', { class: 'label', text: m.wait, style: { padding: '10px 22px', borderRadius: '999px', border: '2px solid var(--line)', whiteSpace: 'nowrap' } });
            wait = h('div', { class: 'abs', style: { left: W / 2 + 'px', top: y + 'px', transform: 'translateX(-50%)' } }, [pill]);
            wait.inner = pill; root.append(wait); y += waitH;
          }
          const right = m.from === 1, side = right ? { right: W - colR + 'px' } : { left: colL + 'px' };
          const bub = h('div', { class: 'panel', style: {
            maxWidth: maxW + 'px', padding: m.sub ? '26px 36px' : '28px 36px', whiteSpace: 'nowrap',
            borderRadius: right ? 'var(--radius) var(--radius) 6px var(--radius)' : 'var(--radius) var(--radius) var(--radius) 6px',
            border: '3px solid ' + (m.accent ? 'var(--accent)' : 'transparent') } }, [
            h('div', { class: 'display' + (m.accent ? ' accent' : ''), text: m.label, style: { fontSize: SZ.body * 1.15 + 'px' } }),
            m.sub ? h('div', { class: 'label', text: m.sub, style: { fontSize: SZ.label * 0.85 + 'px', marginTop: '8px' } }) : null,
          ]);
          const dots = [0, 1, 2].map(() => h('div', { style: { width: '12px', height: '12px', borderRadius: '50%', background: 'var(--muted)' } }));
          const typing = h('div', { class: 'abs panel', style: { ...side, top: y + bubH(m) / 2 - 28 + 'px', height: '56px', padding: '0 24px', display: 'flex', alignItems: 'center', gap: '9px', borderRadius: '28px' } }, dots);
          const holder = h('div', { class: 'abs', style: { ...side, top: y + 'px' } }, [bub]);
          root.append(typing, holder);
          y += bubH(m) + gapB;
          return { bub, typing, dots, wait };
        });
        return { tl, avs, items, corner: cornerLogo(root, o) };
      },
      update(t, st) {
        enter(st.tl, t, 0);
        st.avs.forEach((av, i) => enter(av, t, 0.3 + i * ST * 2, { rise: 16 }));
        st.items.forEach((it, i) => {
          const at = ats[i], ts = at - TYPE;
          if (it.wait) enter(it.wait.inner, t, ts - 0.6, { rise: 10 });
          const on = t >= ts && t < at;
          it.typing.style.opacity = on ? 1 : 0;
          it.dots.forEach((d, j) => { d.style.transform = `translateY(${on ? -6 * Math.max(0, Math.sin((t - ts) * 14 - j * 0.9)) : 0}px)`; });
          enter(it.bub, t, at, { rise: 18 });
        });
        if (st.corner) st.corner.style.opacity = p(t, 0.2, 0.6);
      },
    };
  }

  // ------------------------------------------------------------------ phone
  /** An app on a phone: an optional notification slides in, then checklist items tick off one by one.
   * Points beside the phone carry the message. {title, points:[text], app, screen, notification:{title, text},
   * items:[{label, sub, done}], step: 0.7} — items with done:false stay open. */
  function phone(o) {
    const items = o.items || [], pts = o.points || [], stepT = o.step || 0.7;
    const nt = o.notification ? { in: 1.0, out: 3.0 } : null;
    const tick0 = (nt ? nt.out + 0.4 : 1.4);
    const tickAt = i => tick0 + i * stepT;
    const end = Math.max(tickAt(Math.max(0, items.length - 1)) + 0.6, 0.9 + stagger(pts.length, ST * 3) + ENTER);
    return {
      id: o.id, theme: o.theme, dur: durFor(o, end),
      build(root) {
        const tl = titleEl(root, o.title || '');
        const rowH = 112, listTop = 250, PW = 440;
        const PH = Math.min(H - 220, Math.max(560, listTop + items.length * rowH + 40));
        const areaTop = MG * 0.8 + SZ.h2 * 2.2, px = W - MG - PW - 120, py = areaTop + (H - 40 - areaTop - PH) / 2;
        const body = h('div', { class: 'abs', style: { left: px + 'px', top: py + 'px', width: PW + 'px', height: PH + 'px',
          borderRadius: '64px', border: '12px solid var(--line)', background: 'var(--panel)', overflow: 'hidden' } });
        const notch = h('div', { class: 'abs', style: { left: '50%', top: '16px', width: '110px', height: '30px', marginLeft: '-55px', borderRadius: '15px', background: 'var(--line)' } });
        const IN = 36;
        const head = h('div', { class: 'abs', style: { left: IN + 'px', right: IN + 'px', top: '92px' } }, [
          h('div', { class: 'label', text: o.app || (B.name || ''), style: { fontSize: SZ.label * 0.85 + 'px' } }),
          h('div', { class: 'display', text: o.screen || 'Today', style: { fontSize: SZ.h2 * 0.62 + 'px', marginTop: '10px', whiteSpace: 'nowrap' } }),
        ]);
        body.append(notch, head);
        const rows = items.map((it, i) => {
          const y = listTop + i * rowH;
          const svg = s('svg', { width: 48, height: 48, class: 'abs', style: `left:${IN}px;top:${y}px` });
          const ring = s('circle', { cx: 24, cy: 24, r: 20, style: 'fill:none;stroke:var(--muted);stroke-width:3' });
          const fill = s('circle', { cx: 24, cy: 24, r: 20, style: 'fill:var(--accent)' });
          const chk = s('path', { d: 'M14 25 L21 32 L35 17', style: 'fill:none;stroke:var(--panel);stroke-width:4;stroke-linecap:round;stroke-linejoin:round' });
          svg.append(ring, fill, chk);
          const txt = h('div', { class: 'abs', style: { left: IN + 70 + 'px', right: IN + 'px', top: y + 2 + 'px' } }, [
            h('div', { class: 'display', text: it.label, style: { fontSize: SZ.body * 0.85 + 'px', whiteSpace: 'nowrap' } }),
            it.sub ? h('div', { class: 'label', text: it.sub, style: { fontSize: SZ.label * 0.75 + 'px', marginTop: '6px' } }) : null,
          ]);
          const sep = i < items.length - 1 ? h('div', { class: 'abs', style: { left: IN + 'px', right: IN + 'px', top: y + rowH - 28 + 'px', height: '2px', background: 'var(--line)' } }) : null;
          body.append(svg, txt); if (sep) body.append(sep);
          prepDraw(chk);
          return { svg, fill, chk, txt, sep, it };
        });
        let note = null;
        if (o.notification) {
          note = h('div', { class: 'abs', style: { left: '18px', right: '18px', top: '64px', padding: '22px 26px', borderRadius: '28px',
            background: 'var(--bg)', border: '2px solid var(--line)' } }, [
            h('div', { class: 'label', text: o.notification.title || o.app || '', style: { fontSize: SZ.label * 0.75 + 'px' } }),
            h('div', { class: 'display', text: o.notification.text, style: { fontSize: SZ.body * 0.8 + 'px', marginTop: '8px', lineHeight: 1.2 } }),
          ]);
          body.append(note);
        }
        root.append(body);
        const ptEls = pts.map((tx, i) => {
          const el = h('div', { class: 'abs', style: { left: MG + 'px', width: px - MG - 120 + 'px', top: py + PH / 2 - (pts.length * 150 - 40) / 2 + i * 150 + 'px' } }, [
            h('div', { style: { width: '44px', height: '3px', background: 'var(--line)', marginBottom: '20px', borderRadius: '2px' } }),
            h('div', { class: 'display body', text: tx, style: { fontSize: SZ.body * 1.15 + 'px', lineHeight: 1.25 } }),
          ]);
          root.append(el); return el;
        });
        return { tl, body, rows, note, ptEls, corner: cornerLogo(root, o) };
      },
      update(t, st) {
        enter(st.tl, t, 0);
        enter(st.body, t, 0.2, { rise: 40 });
        st.ptEls.forEach((el, i) => enter(el, t, 0.9 + stagger(i, ST * 3), { rise: 16 }));
        st.rows.forEach((r, i) => {
          const ta = tickAt(i), done = r.it.done !== false;
          r.svg.style.opacity = r.txt.style.opacity = p(t, 0.6 + i * ST, 0.4);
          if (r.sep) r.sep.style.opacity = p(t, 0.6 + i * ST, 0.4);
          const k = done ? p(t, ta, 0.35, 'out-back') : 0;
          r.fill.setAttribute('r', 20 * Math.max(0, k));
          draw(r.chk, done ? p(t, ta + 0.15, 0.3) : 0);
          r.txt.firstChild.style.opacity = 1 - 0.35 * (done ? p(t, ta + 0.2, 0.3) : 0);
        });
        if (st.note) {
          const k = p(t, nt.in, 0.5) - p(t, nt.out - 0.4, 0.4, 'in-out-cubic');
          st.note.style.opacity = k;
          st.note.style.transform = `translateY(${(k - 1) * 60}px)`;
        }
        if (st.corner) st.corner.style.opacity = p(t, 0.2, 0.6);
      },
    };
  }

  // ------------------------------------------------------------------ split
  /** Side-by-side KPI panels.
   * {title, panels:[{label, value, prefix, suffix, decimals, sign, rows:[{label, value, max, color}], foot, at}]} */
  function split(o) {
    const P = o.panels;
    const ats = P.map((q, i) => q.at != null ? q.at : 0.4 + i * 0.6);
    const end = Math.max(...ats) + 1.6;
    return {
      id: o.id, theme: o.theme, dur: durFor(o, end),
      build(root) {
        const tl = titleEl(root, o.title || '');
        const gap = 100, pw = (W - 2 * MG - gap * (P.length - 1)) / P.length;
        const bigSize = Math.min(SZ.hero * 0.8, SZ.h1 * 1.4), rowH = 96, barH = 52;
        const nRows = Math.max(...P.map(q => (q.rows || []).length));
        const block = 40 + bigSize * 1.1 + 40 + nRows * rowH + 60;
        const areaTop = MG * 0.8 + SZ.h2 * 2.2, areaBot = H - MG * 0.6;
        const top = areaTop + Math.max(0, (areaBot - areaTop - block) / 2);
        const els = P.map((q, i) => {
          const x = MG + i * (pw + gap);
          const lab = h('div', { class: 'label abs', text: q.label, style: { left: x + 'px', top: top + 'px' } });
          const big = h('div', { class: 'display accent abs', style: { left: x - bigSize * 0.03 + 'px', top: top + 36 + 'px', fontSize: bigSize + 'px', lineHeight: 1, fontVariantNumeric: 'tabular-nums' } });
          root.append(lab, big);
          const rowsTop = top + 36 + bigSize * 1.1 + 40;
          const rows = (q.rows || []).map((r, j) => {
            const y = rowsTop + j * rowH;
            const rl = h('div', { class: 'label abs', text: r.label, style: { left: x + 'px', top: y + barH / 2 + 'px', transform: 'translateY(-50%)', width: pw * 0.26 + 'px' } });
            const tw = pw * 0.72, tx = x + pw * 0.28, mx = r.max || 100;
            const track = h('div', { class: 'bar', style: { left: tx + 'px', top: y + 'px', width: tw + 'px', height: barH + 'px', background: 'var(--panel)' } });
            const fill = h('div', { class: 'bar', style: { left: tx + 'px', top: y + 'px', width: Math.min(1, r.value / mx) * tw + 'px', height: barH + 'px', background: color(r.color || 'neutral') } });
            const v = h('div', { class: 'label abs', style: { left: tx + Math.min(1, r.value / mx) * tw - 16 + 'px', top: y + barH / 2 + 'px', transform: 'translate(-100%,-50%)', color: r.color === 'accent' ? 'var(--bg)' : 'var(--fg)' } });
            root.append(rl, track, fill, v);
            return { rl, track, fill, v, r, tx, wf: Math.min(1, r.value / mx) * tw };
          });
          const foot = q.foot ? h('div', { class: 'label abs', text: q.foot, style: { left: x + 'px', top: rowsTop + nRows * rowH + 16 + 'px', width: pw + 'px' } }) : null;
          if (foot) root.append(foot);
          return { lab, big, rows, foot, q };
        });
        return { tl, els, corner: cornerLogo(root, o) };
      },
      update(t, st) {
        enter(st.tl, t, 0);
        st.els.forEach((E, i) => {
          const at = ats[i];
          enter(E.lab, t, at);
          const k = p(t, at + 0.1, 1.2, 'out-quart');
          E.big.style.opacity = p(t, at + 0.05, 0.3);
          E.big.textContent = num(E.q, E.q.value * k);
          E.rows.forEach((R, j) => {
            const kj = p(t, at + 0.3 + j * 0.15, 0.9, 'out-quart');
            R.rl.style.opacity = p(t, at + 0.2 + j * 0.15, 0.4);
            R.track.style.opacity = p(t, at + 0.2 + j * 0.15, 0.4);
            R.fill.style.transform = `scaleX(${kj})`;
            R.v.textContent = fmt(R.r.value * kj, { suffix: R.r.suffix != null ? R.r.suffix : '%', decimals: R.r.decimals });
            R.v.style.left = R.tx + R.wf * kj - 16 + 'px';
            R.v.style.opacity = p(t, at + 0.6 + j * 0.15, 0.3);
          });
          if (E.foot) E.foot.style.opacity = p(t, at + 0.8, 0.5);
        });
        if (st.corner) st.corner.style.opacity = p(t, 0.2, 0.6);
      },
    };
  }

  // -------------------------------------------------------------------- end
  /** End card. {title, kicker:'Powered by', logo:true} */
  function end(o) {
    const endT = 1.6;
    return {
      id: o.id, theme: o.theme || 'dark', dur: durFor(o, endT + 0.6),
      build(root) {
        const t = h('div', { class: 'display h1 abs', text: o.title || '', style: { left: 0, right: 0, top: H * 0.36 + 'px', textAlign: 'center' } });
        const kick = o.kicker ? h('div', { class: 'label abs', text: o.kicker, style: { left: 0, right: 0, top: H * 0.36 + SZ.h1 * 1.35 + 'px', textAlign: 'center' } }) : null;
        const lg = o.logo === false ? null : h('div', { class: 'abs', style: { left: '50%', top: H * 0.36 + SZ.h1 * 1.35 + 40 + 'px', transform: 'translateX(-50%)' } }, [wordmark(SZ.h2 * 1.3)]);
        root.append(t); if (kick) root.append(kick); if (lg) root.append(lg);
        return { t, kick, lg };
      },
      update(t, st) {
        enter(st.t, t, 0.1);
        if (st.kick) st.kick.style.opacity = p(t, 0.7, 0.5);
        if (st.lg) { const k = p(t, 0.9, 0.7); st.lg.style.opacity = k; }
      },
    };
  }

  // ----------------------------------------------------------------- prompt
  /** A natural-language prompt that types itself out, then key phrases get tagged.
   * {title, label:'Prompt', text, cps: chars/sec, tags:[{text:'toasted rye', tag:'Bread'}], send:true} */
  function prompt(o) {
    const cps = o.cps || 38, t0 = 0.6;
    const typeEnd = t0 + o.text.length / cps;
    const tags = o.tags || [];
    const tagAt = typeEnd + 0.45;
    const end = tagAt + stagger(tags.length, ST * 2) + ENTER;
    // split text into plain / tagged segments
    const segs = []; let rest = o.text, pos = 0;
    const found = tags.map(tg => ({ ...tg, i: o.text.indexOf(tg.text) })).filter(x => x.i >= 0).sort((a, b) => a.i - b.i);
    found.forEach(tg => { if (tg.i > pos) segs.push({ s: o.text.slice(pos, tg.i) }); segs.push({ s: tg.text, tag: tg.tag }); pos = tg.i + tg.text.length; });
    if (pos < o.text.length) segs.push({ s: o.text.slice(pos) });
    return {
      id: o.id, theme: o.theme, dur: durFor(o, end),
      build(root) {
        const tl = o.title ? titleEl(root, o.title) : null;
        const boxTop = o.title ? H * 0.32 : H * 0.26;
        const box = h('div', { class: 'abs panel', style: { left: MG + 'px', right: MG + 'px', top: boxTop + 'px', padding: '44px 52px 96px', border: '1.5px solid var(--line)' } });
        const lab = h('div', { class: 'label', text: o.label || 'Prompt', style: { marginBottom: '22px' } });
        const txt = h('div', { class: 'display', style: { fontSize: SZ.h2 * 0.9 + 'px', lineHeight: 2.05, minHeight: SZ.h2 * 0.9 * 2.05 * 2 + 'px' } });
        let tagIdx = 0;
        const S2 = segs.map(sg => {
          const span = h('span', { style: { position: 'relative', whiteSpace: 'pre-wrap' } });
          let under = null, tag = null;
          if (sg.tag) {
            under = h('span', { class: 'abs', style: { left: 0, right: 0, bottom: '0.12em', height: '3px', background: 'var(--accent)', transformOrigin: '0 50%' } });
            tag = h('span', { class: 'label abs', text: sg.tag, style: { left: 0, top: '100%', marginTop: '0.2em', fontSize: SZ.label * 1.05 + 'px', whiteSpace: 'nowrap', color: 'var(--accent)', lineHeight: 1 } });
            sg.ti = tagIdx++;
          }
          txt.append(span);
          return { sg, span, under, tag, textNode: document.createTextNode('') };
        });
        S2.forEach(x => { x.span.append(x.textNode); if (x.under) x.span.append(x.under, x.tag); });
        const caret = h('span', { style: { display: 'inline-block', width: '3px', height: '1.05em', background: 'var(--fg)', verticalAlign: '-0.15em', marginLeft: '2px' } });
        const send = o.send === false ? null : h('div', { class: 'abs', style: { right: '36px', bottom: '30px', width: '52px', height: '52px', borderRadius: 'var(--radius)', background: 'var(--line)', display: 'flex', alignItems: 'center', justifyContent: 'center' } },
          [h('div', { style: { width: 0, height: 0, borderLeft: '16px solid var(--bg)', borderTop: '10px solid transparent', borderBottom: '10px solid transparent', marginLeft: '4px' } })]);
        box.append(lab, txt); if (send) box.append(send);
        root.append(box);
        return { tl, box, S2, caret, send, txt };
      },
      update(t, st) {
        if (st.tl) enter(st.tl, t, 0);
        enter(st.box, t, 0.15, { rise: 16 });
        let n = Math.floor(clamp((t - t0) * cps, 0, o.text.length));
        let last = st.S2[0];
        st.S2.forEach(x => {
          const k = Math.max(0, Math.min(x.sg.s.length, n)); n -= x.sg.s.length;
          x.textNode.nodeValue = x.sg.s.slice(0, k);
          if (k > 0) last = x;
          if (x.under) {
            const at = tagAt + stagger(x.sg.ti, ST * 2);
            x.under.style.transform = `scaleX(${p(t, at, 0.45)})`;
            x.tag.style.opacity = p(t, at + 0.15, 0.35);
            x.span.style.color = p(t, at, 0.3) > 0.5 ? 'var(--accent)' : '';
          }
        });
        // caret follows the text; blinks once typing is done
        if (st.caret.parentNode !== last.span) last.span.insertBefore(st.caret, last.textNode.nextSibling);
        st.caret.style.opacity = t < t0 ? 0 : t < typeEnd ? 1 : (Math.floor((t - typeEnd) * 2) % 2 ? 0 : 1) * (t < tagAt ? 1 : 0);
        if (st.send) st.send.style.background = t > typeEnd + 0.2 ? 'var(--accent)' : 'var(--line)';
      },
    };
  }

  // ------------------------------------------------------------------- form
  /** A legacy-system entry screen. Empty with a waiting cursor, or filling field by field.
   * {title, header:'ORDER ENTRY · SCR 02/04', fields:[{label:'BREAD CD', value:'RYE', hint:'3-char code'}],
   *  columns:2, fill:true, cps:22, counter:true, footer:'F3=EXIT  F5=REFRESH  F12=CANCEL'} */
  function form(o) {
    const F = o.fields, cols = o.columns || 2, fill = o.fill !== false;
    const cps = o.cps || 24, t0 = 0.8, gapT = o.field_gap || 0.12;
    const starts = []; let tt = t0;
    F.forEach(f => { starts.push(tt); tt += (String(f.value || '').length / cps) + gapT; });
    const end = fill ? tt + 0.3 : 0.5 + stagger(F.length, 0.04) + ENTER;
    return {
      id: o.id, theme: o.theme, dur: durFor(o, end),
      build(root) {
        const tl = o.title ? titleEl(root, o.title) : null;
        const top = o.title ? MG * 0.8 + SZ.h2 * 2.2 : MG;
        const scr = h('div', { class: 'abs panel term', style: { left: MG + 'px', right: MG + 'px', top: top + 'px', bottom: MG * 0.7 + 'px', border: '1.5px solid var(--line)', fontFamily: 'var(--font-mono)' } });
        const head = h('div', { class: 'label', style: { display: 'flex', justifyContent: 'space-between', padding: '22px 40px', borderBottom: '1.5px solid var(--line)', color: 'var(--fg)' } }, [h('span', { text: o.header || 'ENTRY SCREEN' }), h('span', { text: o.header_right || '' })]);
        const grid = h('div', { class: 'abs', style: { left: '40px', right: '40px', top: '78px', bottom: '70px', display: 'grid', gridTemplateColumns: `repeat(${cols}, 1fr)`, columnGap: '72px', alignContent: F.length / cols <= 4 ? 'start' : 'space-evenly', rowGap: F.length / cols <= 4 ? '64px' : '0', paddingTop: F.length / cols <= 4 ? '48px' : '0' } });
        const R = F.map(f => {
          const lab = h('div', { class: 'label', text: f.label, style: { width: '40%', flex: 'none', fontSize: SZ.label * 1.2 + 'px' } });
          const slotW = Math.max(String(f.value || '').length, f.width || 8);
          const val = h('div', { style: { fontFamily: 'var(--font-mono)', fontSize: SZ.label * 1.9 + 'px', letterSpacing: '0.06em', color: 'var(--accent)', borderBottom: '2px dashed var(--muted)', minWidth: slotW * 0.75 + 'em', flex: 1, height: '1.5em', whiteSpace: 'pre' } });
          const row = h('div', { style: { display: 'flex', alignItems: 'center', gap: '18px' } }, [lab, val]);
          grid.append(row);
          return { row, val, f };
        });
        const foot = h('div', { class: 'label abs', text: o.footer || 'F3=EXIT   F5=REFRESH   F12=CANCEL', style: { left: '40px', bottom: '22px' } });
        const counter = o.counter !== false && fill ? h('div', { class: 'label abs', style: { right: '40px', bottom: '22px', color: 'var(--fg)' } }) : null;
        if (F.length / cols <= 4) { scr.style.bottom = 'auto'; scr.style.height = 78 + 70 + 48 + Math.ceil(F.length / cols) * 112 + 'px'; }
        scr.append(head, grid, foot); if (counter) scr.append(counter);
        root.append(scr);
        const cursor = h('span', { style: { display: 'inline-block', width: '0.6em', height: '1.1em', background: 'var(--fg)', verticalAlign: '-0.2em' } });
        return { tl, scr, R, counter, cursor, head, foot };
      },
      update(t, st) {
        if (st.tl) enter(st.tl, t, 0);
        enter(st.scr, t, 0.1, { rise: 16 });
        let done = 0, active = -1;
        st.R.forEach((R, i) => {
          R.row.style.opacity = p(t, 0.35 + i * 0.04, 0.4);
          const v = String(R.f.value || '');
          if (!fill) { R.val.textContent = ''; return; }
          const k = Math.floor(clamp((t - starts[i]) * cps, 0, v.length));
          R.val.textContent = v.slice(0, k);
          if (k >= v.length && t >= starts[i]) done++;
          if (t >= starts[i] && k < v.length) active = i;
        });
        if (!fill) active = 0;
        const blink = Math.floor(t * 2) % 2 === 0;
        if (active >= 0) { st.R[active].val.append(st.cursor); st.cursor.style.opacity = fill || blink ? 1 : 0; }
        else if (st.cursor.parentNode) st.cursor.remove();
        if (st.counter) {
          st.counter.textContent = `${done}/${st.R.length} FIELDS`;
          st.counter.style.color = done === st.R.length ? 'var(--accent)' : 'var(--fg)';
        }
      },
    };
  }

  // ------------------------------------------------------------------ steps
  /** Numbered process, left to right, connected by a line that draws between steps.
   * {title, steps:[{title, text}], step_gap: seconds between steps} */
  function steps(o) {
    const N = o.steps.length, gapT = o.step_gap || 0.55;
    const at = i => 0.4 + i * gapT;
    const end = at(N - 1) + ENTER + 0.2;
    return {
      id: o.id, theme: o.theme, dur: durFor(o, end),
      build(root) {
        const tl = o.title ? titleEl(root, o.title) : null;
        const cw = (W - 2 * MG) / N, cy = H * 0.5, r = 58;
        const lines = [], items = [];
        for (let i = 0; i < N - 1; i++) {
          const x0 = MG + cw * i + cw / 2 + r + 14, x1 = MG + cw * (i + 1) + cw / 2 - r - 14;
          const ln = h('div', { class: 'hline', style: { left: x0 + 'px', width: x1 - x0 + 'px', top: cy + 'px', height: '2px', background: 'var(--muted)' } });
          root.append(ln); lines.push(ln);
        }
        o.steps.forEach((st, i) => {
          const cx = MG + cw * i + cw / 2;
          const dot = h('div', { class: 'abs display num', text: String(i + 1), style: { left: cx - r + 'px', top: cy - r + 'px', width: 2 * r + 'px', height: 2 * r + 'px', borderRadius: '50%', border: '2px solid var(--accent)', color: 'var(--accent)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: r * 0.95 + 'px' } });
          const txt = h('div', { class: 'abs', style: { left: cx - cw / 2 + 24 + 'px', width: cw - 48 + 'px', top: cy + r + 40 + 'px', textAlign: 'center' } }, [
            h('div', { class: 'display', text: st.title, style: { fontSize: SZ.body * 1.3 + 'px' } }),
            st.text ? h('div', { class: 'body muted', text: st.text, style: { fontSize: SZ.body * 0.9 + 'px', marginTop: '14px' } }) : null,
          ]);
          root.append(dot, txt); items.push({ dot, txt });
        });
        return { tl, lines, items, corner: cornerLogo(root, o) };
      },
      update(t, st) {
        if (st.tl) enter(st.tl, t, 0);
        st.items.forEach((it, i) => {
          const k = p(t, at(i), 0.5, 'out-back');
          it.dot.style.opacity = p(t, at(i), 0.25);
          it.dot.style.transform = `scale(${lerp(0.5, 1, k)})`;
          it.dot.style.background = t > at(i) + 0.35 ? 'var(--accent)' : 'transparent';
          it.dot.style.color = t > at(i) + 0.35 ? 'var(--bg)' : 'var(--accent)';
          enter(it.txt, t, at(i) + 0.12);
        });
        st.lines.forEach((ln, i) => (ln.style.transform = `scaleX(${p(t, at(i) + 0.2, gapT, 'in-out-cubic')})`));
        if (st.corner) st.corner.style.opacity = p(t, 0.2, 0.6);
      },
    };
  }

  // --------------------------------------------------------------- features
  /** 2–4 cards in a row, each with a marker, a title and a line of text.
   * {title, items:[{title, text, mark:'01'}]} */
  function features(o) {
    const N = o.items.length;
    const end = 0.4 + stagger(N - 1, ST * 2.5) + ENTER;
    return {
      id: o.id, theme: o.theme, dur: durFor(o, end),
      build(root) {
        const tl = o.title ? titleEl(root, o.title) : null;
        const gap = 32, cw = (W - 2 * MG - gap * (N - 1)) / N, top = MG * 0.8 + SZ.h2 * 2.6, ch = Math.min(H - top - MG, 560);
        const cards = o.items.map((it, i) => {
          const c = h('div', { class: 'abs panel', style: { left: MG + i * (cw + gap) + 'px', top: top + 'px', width: cw + 'px', height: ch + 'px', padding: '48px 44px' } }, [
            h('div', { class: 'display accent num', text: it.mark || String(i + 1).padStart(2, '0'), style: { fontSize: SZ.h2 * 1.1 + 'px' } }),
            h('div', { style: { height: '3px', width: '56px', background: 'var(--accent)', margin: '28px 0 36px', borderRadius: '2px' } }),
            h('div', { class: 'display', text: it.title, style: { fontSize: SZ.body * 1.45 + 'px', lineHeight: 1.12 } }),
            it.text ? h('div', { class: 'body muted', text: it.text, style: { marginTop: '20px', fontSize: SZ.body * 0.95 + 'px' } }) : null,
          ]);
          root.append(c); return c;
        });
        return { tl, cards, corner: cornerLogo(root, o) };
      },
      update(t, st) {
        if (st.tl) enter(st.tl, t, 0);
        st.cards.forEach((c, i) => enter(c, t, 0.4 + stagger(i, ST * 2.5)));
        if (st.corner) st.corner.style.opacity = p(t, 0.2, 0.6);
      },
    };
  }

  // ------------------------------------------------------------------- line
  /** Line chart that draws on, with an end label counting to the last value.
   * {title, caption, x:['Jan',..], series:[{label, values:[..], color}], max, min, suffix, decimals,
   *  highlight: series index (default last; gets area fill + end label)} */
  function line(o) {
    const SER = o.series, n = o.x.length;
    const hi = o.highlight != null ? o.highlight : SER.length - 1;
    const drawDur = o.draw_dur || 1.8;
    const end = 0.6 + drawDur + 0.5;
    return {
      id: o.id, theme: o.theme, dur: durFor(o, end),
      build(root) {
        const tl = titleEl(root, o.title || '');
        const capY = MG * 0.8 + SZ.h2 * 1.6;
        const cap = o.caption ? h('div', { class: 'label abs', text: o.caption, style: { left: MG + 'px', top: capY + 'px' } }) : null;
        if (cap) root.append(cap);
        let legend = null;
        if (SER.length > 1) {
          legend = h('div', { class: 'abs label', style: { right: MG + 'px', top: capY + 'px', display: 'flex', gap: '28px' } },
            SER.map((se, i) => h('span', { style: { display: 'flex', alignItems: 'center', gap: '10px' } }, [h('span', { style: { width: '22px', height: '4px', background: color(se.color || (i === hi ? 'accent' : 'neutral')), display: 'inline-block' } }), se.label])));
          root.append(legend);
        }
        const x0 = MG + 90, x1 = W - MG - 140, y0 = capY + 100, y1 = H - MG * 1.5;
        const all = SER.flatMap(se => se.values);
        const max = o.max != null ? o.max : Math.max(...all) * 1.1, min = o.min != null ? o.min : 0;
        const X = i => lerp(x0, x1, i / (n - 1)), Y = v => lerp(y1, y0, (v - min) / (max - min));
        const grid = [0, 0.5, 1].map(f => {
          const v = lerp(min, max, f), y = Y(v);
          const ln = h('div', { class: 'hline', style: { left: x0 + 'px', width: x1 - x0 + 'px', top: y + 'px' } });
          const lb = h('div', { class: 'label abs', text: fmt(v, { suffix: o.suffix, decimals: o.axis_decimals || 0 }), style: { left: MG + 'px', top: y - 11 + 'px' } });
          root.append(ln, lb); return [ln, lb];
        }).flat();
        const xl = o.x.map((x, i) => { const el = h('div', { class: 'label abs', text: x, style: { left: X(i) + 'px', top: y1 + 18 + 'px', transform: 'translateX(-50%)' } }); root.append(el); return el; });
        const svg = s('svg', { width: W, height: H, class: 'abs', style: 'left:0;top:0' });
        const paths = SER.map((se, si) => {
          const d = se.values.map((v, i) => `${i ? 'L' : 'M'}${X(i)} ${Y(v)}`).join(' ');
          const c = color(se.color || (si === hi ? 'accent' : 'neutral'));
          let area = null;
          if (si === hi) { area = s('path', { d: d + ` L${X(n - 1)} ${y1} L${X(0)} ${y1} Z`, style: `fill:${c};opacity:0;stroke:none` }); svg.append(area); }
          const pa = s('path', { d, style: `fill:none;stroke:${c};stroke-width:${si === hi ? 5 : 3};stroke-linejoin:round;stroke-linecap:round` });
          svg.append(pa);
          return { pa, area, se };
        });
        const dot = s('circle', { r: 9, style: `fill:var(--accent)` }); svg.append(dot);
        root.append(svg);
        const endLab = h('div', { class: 'display accent num abs', style: { fontSize: SZ.body * 1.2 + 'px', whiteSpace: 'nowrap' } });
        root.append(endLab);
        paths.forEach(P => prepDraw(P.pa));
        return { tl, cap, legend, grid, xl, paths, dot, endLab, X, Y, corner: cornerLogo(root, o) };
      },
      update(t, st) {
        enter(st.tl, t, 0);
        if (st.cap) st.cap.style.opacity = p(t, 0.2, 0.5);
        if (st.legend) st.legend.style.opacity = p(t, 0.3, 0.5);
        st.grid.forEach(el => (el.style.opacity = p(t, 0.25, 0.5)));
        st.xl.forEach((el, i) => (el.style.opacity = p(t, 0.3 + i * 0.03, 0.4)));
        const k = p(t, 0.6, drawDur, 'in-out-cubic');
        st.paths.forEach((P, si) => { draw(P.pa, si === hi ? k : p(t, 0.5, drawDur, 'in-out-cubic')); if (P.area) P.area.style.opacity = 0.14 * p(t, 0.6 + drawDur * 0.8, 0.6); });
        const H0 = st.paths[hi], pt = along(H0.pa, k);
        st.dot.setAttribute('cx', pt.x); st.dot.setAttribute('cy', pt.y);
        st.dot.style.opacity = t > 0.6 ? 1 : 0;
        const vals = H0.se.values, fi = k * (vals.length - 1), i0 = Math.floor(fi), i1 = Math.min(vals.length - 1, i0 + 1);
        const v = lerp(vals[i0], vals[i1], fi - i0);
        st.endLab.textContent = num(o, v);
        st.endLab.style.left = pt.x + 22 + 'px'; st.endLab.style.top = pt.y - SZ.body * 0.7 + 'px';
        st.endLab.style.opacity = p(t, 0.7, 0.3);
        if (st.corner) st.corner.style.opacity = p(t, 0.2, 0.6);
      },
    };
  }

  // --------------------------------------------------------------- timeline
  /** Milestones on a horizontal line, labels alternating above and below.
   * {title, events:[{when:'Q1', label:'Pilot', text, highlight}]} */
  function timeline(o) {
    const E = o.events, N = E.length;
    const lineDur = 0.4 + N * 0.35;
    const at = i => 0.5 + (i / Math.max(1, N - 1)) * (lineDur - 0.2);
    const end = at(N - 1) + ENTER;
    return {
      id: o.id, theme: o.theme, dur: durFor(o, end),
      build(root) {
        const tl = o.title ? titleEl(root, o.title) : null;
        const x0 = MG + 40, x1 = W - MG - 40, cy = H * 0.56;
        const ln = h('div', { class: 'hline', style: { left: x0 + 'px', width: x1 - x0 + 'px', top: cy + 'px', height: '3px', background: 'var(--line)' } });
        root.append(ln);
        const ev = E.map((e, i) => {
          const x = lerp(x0 + 60, x1 - 60, N === 1 ? 0.5 : i / (N - 1)), up = i % 2 === 0;
          const dot = h('div', { class: 'abs', style: { left: x - 13 + 'px', top: cy - 12 + 'px', width: '26px', height: '26px', borderRadius: '50%', background: e.highlight ? 'var(--accent)' : 'var(--bg)', border: '3px solid ' + (e.highlight ? 'var(--accent)' : 'var(--muted)') } });
          const stem = h('div', { class: 'vline', style: { left: x + 'px', top: (up ? cy - 70 : cy + 20) + 'px', height: '50px', background: 'var(--line)' } });
          const lab = h('div', { class: 'abs', style: { left: x + 'px', width: '360px', transform: 'translateX(-50%)', textAlign: 'center', ...(up ? { bottom: H - cy + 84 + 'px' } : { top: cy + 84 + 'px' }) } }, [
            h('div', { class: 'label' + (e.highlight ? ' accent' : ''), text: e.when, style: e.highlight ? { color: 'var(--accent)' } : {} }),
            h('div', { class: 'display', text: e.label, style: { fontSize: SZ.body * 1.05 + 'px', marginTop: '8px' } }),
            e.text ? h('div', { class: 'body muted', text: e.text, style: { fontSize: SZ.body * 0.66 + 'px', marginTop: '8px' } }) : null,
          ]);
          root.append(stem, dot, lab); return { dot, stem, lab };
        });
        return { tl, ln, ev, corner: cornerLogo(root, o) };
      },
      update(t, st) {
        if (st.tl) enter(st.tl, t, 0);
        st.ln.style.transform = `scaleX(${p(t, 0.3, lineDur, 'in-out-cubic')})`;
        st.ev.forEach((e, i) => {
          const k = p(t, at(i), 0.4, 'out-back');
          e.dot.style.opacity = p(t, at(i), 0.2); e.dot.style.transform = `scale(${lerp(0.3, 1, k)})`;
          e.stem.style.transform = `scaleY(${p(t, at(i) + 0.1, 0.3)})`;
          enter(e.lab, t, at(i) + 0.15, { rise: i % 2 === 0 ? 20 : -20, extra: ' translateX(-50%)' });
        });
        if (st.corner) st.corner.style.opacity = p(t, 0.2, 0.6);
      },
    };
  }

  // ------------------------------------------------------------------ quote
  /** A pull quote with attribution. Only use real quotes with permission; templates use placeholders.
   * {quote, name, role} */
  function quote(o) {
    const words = o.quote.split(' ');
    const wEnd = 0.4 + words.length * 0.035;
    const end = wEnd + ENTER + 0.3;
    return {
      id: o.id, theme: o.theme, dur: durFor(o, end + (o.read_time || words.length * 0.12)),
      build(root) {
        const mark = h('div', { class: 'display accent abs', text: '“', style: { left: MG - 8 + 'px', top: H * 0.12 + 'px', fontSize: SZ.hero * 1.2 + 'px', lineHeight: 1 } });
        const wrap = h('div', { class: 'abs', style: { left: MG + 'px', right: MG * 2 + 'px', top: H * 0.34 + 'px' } });
        const q = h('div', { class: 'display', style: { fontSize: SZ.h2 * 1.15 + 'px', lineHeight: 1.22 } });
        const ws = words.map(w => { const sp = h('span', { text: w + ' ', style: { display: 'inline-block', whiteSpace: 'pre' } }); q.append(sp); return sp; });
        const who = h('div', { style: { marginTop: '64px', display: 'flex', alignItems: 'center', gap: '22px' } }, [
          h('div', { style: { width: '56px', height: '3px', background: 'var(--accent)' } }),
          h('div', {}, [h('div', { class: 'display body', text: o.name || '' }), o.role ? h('div', { class: 'label', text: o.role, style: { marginTop: '6px' } }) : null]),
        ]);
        wrap.append(q, who); root.append(mark, wrap);
        return { mark, ws, who };
      },
      update(t, st) {
        st.mark.style.opacity = p(t, 0.1, 0.5);
        st.ws.forEach((w, i) => enter(w, t, 0.4 + i * 0.035, { rise: 14, dur: 0.5 }));
        enter(st.who, t, wEnd + 0.2);
      },
    };
  }

  window.Scenes = { title, section, stat, bars, columns, flow, cycle, exchange, phone, split, end, prompt, form, steps, features, line, timeline, quote, wordmark, durFor };
})();
