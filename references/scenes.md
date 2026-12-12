# Scene library reference

Every scene is `Video.add(Scenes.<type>({...}))` in `video.html` (templates alias `Scenes` as `S`).
All examples below use made-up sample content.

Options every scene accepts:

| option | meaning |
|---|---|
| `id` | short unique name; used for file names and `--scenes` re-renders |
| `theme` | `'dark'` or `'light'`; default follows `motion.theme_rhythm` in BRANDING.md |
| `dur` | seconds; default = animation length + `motion.hold`, at least `motion.scene` |
| `corner_logo` | `true` puts a small logo/wordmark top-right |

Numbers accept `prefix`, `suffix`, `decimals`, `sign` (show `+` on positives) and render negatives
with a true minus sign (−). Colors are token names: `'accent'`, `'neutral'`, `'muted'`, `'fg'`,
`'line'`. Raw CSS colors work but break brand consistency.

| type | use it for |
|---|---|
| `title` | hook or closing statement, 1–3 lines |
| `section` | chapter card with index number and a dot/square motif |
| `stat` | one hero number that counts up |
| `bars` | horizontal comparison of a few values |
| `columns` | grouped vertical bars (before/after across categories) |
| `line` | a trend over time, one or more series |
| `split` | 2–3 KPI panels side by side |
| `flow` | input → hub → branches diagram |
| `cycle` | a loop of steps around a hub, with an optional way out |
| `steps` | numbered process, 2–5 steps |
| `features` | 2–4 cards: benefits, capabilities |
| `timeline` | milestones or a roadmap |
| `prompt` | a natural-language request typing out, key phrases tagged |
| `form` | a legacy / terminal entry screen, empty or filling in |
| `quote` | a pull quote with attribution (real quotes only) |
| `end` | end card with wordmark/logo |

## title
```js
S.title({ kicker: 'Introducing', lines: ['Meet Relay.', 'Email that sorts itself.'], accent: [0], size: 'h1' })
```
`accent`: line indexes drawn in the accent color. `size`: `'h1'` (default), `'h2'`, `'hero'`. `align: 'top'` pins it to the top.

## section
```js
S.section({ index: 1, title: "Here's what's new.", motif: { count: 12, fill: 3 } })        // 3 of 12 lit
S.section({ index: 2, title: 'Three ways in.', motif: { groups: [4, 4, 4], accent_group: 1 } })
```
Motif shape comes from `layout.motif` in BRANDING.md (`dot` or `square`).

## stat
```js
S.stat({ index: 2, value: 48, prefix: '+', suffix: '%', label: 'weekly active teams since July.', bar: 0.48 })
```
`from` (default 0), `count_dur` (default 1.4 s), `bar` 0..1 for a proportion bar.

## bars
```js
S.bars({
  title: 'Where new teams came from.', max: 50, suffix: '%', axis: [0, 25, 50],
  rows: [
    { label: 'Word of mouth', sub: 'referrals', value: 41, color: 'accent', delta: 'top channel' },
    { label: 'Search', value: 27 },
    { label: 'Events', value: 13, note: 'two conferences', at: 2.2 },
  ],
  footnote: 'Share of new teams · sample data',
  label_width: 520,
})
```
`at`: when a row starts (seconds) so a row can land as its own beat. Values above 80% of `max` print inside the bar.

## columns
```js
S.columns({
  title: 'Faster responses in every region.', caption: 'Median first response · minutes',
  series: [{ label: 'Q2', color: 'neutral' }, { label: 'Q3', color: 'accent' }],
  max: 40, suffix: 'm',
  groups: [{ label: 'Americas', values: [32, 18], delta: '−44%' }, { label: 'Europe', values: [28, 17], delta: '−39%' }],
  value_series: 1,                       // which series gets value labels (default: last)
  footnote: { value: '−39% to −44%', text: 'faster first response' },
})
```

## line
```js
S.line({
  title: 'Growth held every month.', caption: 'Weekly active teams · thousands',
  x: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
  series: [{ label: 'Last year', values: [8, 8.4, 8.9, 9.1, 9.6, 9.8] }, { label: 'This year', values: [9, 9.8, 10.9, 11.6, 12.8, 13.5] }],
  min: 0, max: 16, suffix: 'k', decimals: 1, axis_decimals: 0,
  highlight: 1,                          // series that gets the accent, area fill and end label (default: last)
})
```

## split
```js
S.split({
  title: 'Bigger, and happier.',
  panels: [
    { label: 'Retention', value: 94, suffix: '%', rows: [{ label: 'Q2', value: 89 }, { label: 'Q3', value: 94, color: 'accent' }], foot: 'Teams active 90 days later' },
    { label: 'Satisfaction', value: 4.7, decimals: 1, suffix: '/5', at: 1.2,
      rows: [{ label: 'Q2', value: 4.4, max: 5, suffix: '', decimals: 1 }, { label: 'Q3', value: 4.7, max: 5, suffix: '', decimals: 1, color: 'accent' }] },
  ],
})
```
Row `max` (default 100) sets the track's full value; row `suffix` defaults to `%`. Panel `at` delays a panel.

## flow
```js
S.flow({
  title: 'Every scan updates the route.',
  source: { label: 'Scan event' }, hub: { label: 'Router', sub: 'rules + live traffic', glyph: 'R' },
  branches: [
    { label: 'Same-day courier', sub: 'within 20 km', value: 18, suffix: '%' },
    { label: 'Regional van', sub: 'next morning', value: 64, suffix: '%', highlight: true },
    { label: 'Air freight', sub: 'cross-country', value: 18, suffix: '%' },
  ],
})
```
Omit `value` for a pure diagram. A packet travels to the `highlight` branch. `glyph`: character in the hub.

## cycle
```js
S.cycle({
  title: 'Tweak, check, repeat.',
  hub: { label: 'BRANDING.md', sub: 'colors, type, motion', glyph: 'B' },
  steps: [
    { label: 'Write', sub: 'scenes as plain data' },
    { label: 'Preview', sub: 'scrub in a browser' },
    { label: 'Check', sub: 'a still per scene' },
    { label: 'Adjust', sub: 'story or brand' },
  ],
  exit: { label: 'MP4', sub: 'rendered frame by frame', from: 2 },
  laps: 2,
})
```
Use it for work that repeats (iterate, review, retrain) where `flow` would wrongly suggest a one-way
trip. Keep it to 3–6 steps. With an `exit`, the loop starts centered, then pans left to make room for it. Steps run clockwise and the `exit.from` step sits at 3 o'clock. A packet
circles `laps` times (`lap` seconds each, default 1.6), then leaves along the accent exit line to the
`exit` panel. Keep the exit step's label short (about 12 characters); it sits above the exit line.
Without `exit`, the ring is centered and the packet keeps looping.

## steps
```js
S.steps({ title: 'Set up in under a minute.', steps: [
  { title: 'Connect', text: 'Sign in with your account.' },
  { title: 'Choose', text: 'Pick how strict sorting is.' },
  { title: 'Relax', text: 'It runs in the background.' },
], step_gap: 0.55 })
```

## features
```js
S.features({ title: 'Three things it does for you.', items: [
  { title: 'Sorts every message', text: 'Urgent, reply, FYI or noise.' },
  { title: 'Drafts easy replies', text: 'Ready to send.', mark: 'A' },
  { title: 'Learns your habits', text: 'Corrections improve it.' },
] })
```
`mark` replaces the default `01`, `02`… marker.

## timeline
```js
S.timeline({ title: "What's next.", events: [
  { when: 'Oct', label: 'Mobile beta', text: 'iOS and Android' },
  { when: 'Dec', label: 'EU data region', highlight: true },
  { when: 'Q1', label: 'Public API' },
] })
```

## prompt
```js
S.prompt({
  title: 'Just say what you want.', label: 'Prompt',
  text: 'Book a table for four on Friday at 7, somewhere quiet.',
  tags: [{ text: 'four', tag: 'Party size' }, { text: 'Friday at 7', tag: 'When' }, { text: 'somewhere quiet', tag: 'Preference' }],
  cps: 38, send: true,
})
```
Tag `text` must appear verbatim in `text`. Keep prompts under ~140 characters.

## form
```js
const FIELDS = [{ label: 'PARTY SZ', value: '4', width: 3 }, { label: 'DATE', value: 'FRI', width: 6 }, { label: 'TIME', value: '1900', width: 4 }];
S.form({ title: 'The old way.', header: 'RESERVATIONS · SCR 01', header_right: 'TERM 03', fields: FIELDS, fill: false })
S.form({ title: 'Filled in for you.', header: 'RESERVATIONS · SCR 01', fields: FIELDS, fill: true })
```
`fill:false` = empty screen with a blinking cursor; `fill:true` types each value with an `n/N FIELDS`
counter. Use the same `fields` for both. Options: `columns` (2), `cps` (24), `field_gap`, `counter`, `footer`.
Labels render in the brand's mono face here.

## quote
```js
S.quote({ quote: 'Replace with a real quote you have permission to use.', name: 'Customer name', role: 'Title, Company' })
```
Never invent quotes or attribute words to real people.

## end
```js
S.end({ title: 'Relay', kicker: 'Available today from', logo: true })
```

---

## Custom scenes

When no type fits, write one with the same contract, using brand classes and `M` helpers so it stays on-brand.

```js
Video.add({
  id: 'capacity', theme: 'dark', dur: 4,
  build(root, ctx) {                       // runs once: create DOM, return state
    const title = M.h('div', { class: 'display h2 title-pos', text: 'Half the servers.' });
    const cells = [...Array(20)].map((_, i) => M.h('div', { class: 'bar', style: {
      left: 700 + (i % 10) * 56 + 'px', top: 420 + Math.floor(i / 10) * 120 + 'px', width: '44px', height: '96px',
      background: i < 10 ? 'var(--accent)' : 'var(--line)' } }));
    root.append(title, ...cells);
    return { title, cells };
  },
  update(t, st, ctx) {                     // runs every frame with local time t (seconds)
    M.enter(st.title, t, 0);
    st.cells.forEach((c, i) => M.enter(c, t, 0.4 + i * 0.04, { rise: 20 }));
  },
});
```

Helpers on `M`:
- `M.p(t, start, dur?, ease?)` → eased 0..1 progress (defaults from brand motion tokens)
- `M.enter(el, t, start, {rise, dur, ease, extra})` → standard fade + rise entrance
- `M.fmt(n, {prefix, suffix, decimals, sign})` → formatted number with a true minus sign
- `M.stagger(i)` → i × brand stagger
- `M.h(tag, attrs, children)` / `M.s(tag, attrs, children)` → HTML / SVG elements
- `M.draw(svgPath, k)` → stroke draw-on; `M.along(svgPath, k)` → point along a path
- `M.B` brand tokens, `M.MO` motion tokens, `ctx.W` / `ctx.H` stage size

Classes: `display hero|h1|h2|body`, `label`, `mono`, `accent`, `muted`, `num`, `abs`, `title-pos`,
`bar`, `vbar`, `panel`, `hline`, `vline`, `term` (labels inside become monospace).
CSS variables: `--bg --fg --muted --line --panel --accent --neutral`, `--margin --radius --radius-sm`,
`--s-hero --s-h1 --s-h2 --s-body --s-label`, `--font-display --font-label --font-mono`.

`update()` must be a pure function of `t`: no state carried between frames, no unseeded
`Math.random()`, no `Date.now()`, no CSS transitions or animations. Frames render out of order and in parallel.
