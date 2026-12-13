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

Each type draws one **shape**, and the shape is a claim the viewer reads before any label: `flow` says
"one way, then it splits", `steps` says "in this order, once". Match the beat's shape, not its nouns.

| type | shape it draws | use it for | wrong fit when the content… |
|---|---|---|---|
| `title` | words | hook or closing statement, 1–3 lines | has data worth showing |
| `section` | chapter break | chapter card with index number and a dot/square motif | — |
| `stat` | one number | one hero number that counts up | needs a comparison to mean anything |
| `bars` | ranking | horizontal comparison of a few values | is a share of a whole, or changes over time |
| `columns` | grouped comparison | before/after across categories | has one series only (use `bars`) |
| `line` | trend | a trend over time, one or more series | has under 4 points or no time axis |
| `split` | side by side | 2–3 independent KPI panels | is one quantity broken down |
| `flow` | one-way routing; with `fan: 'all'`, one-way split | each input takes one branch (default); one input broken into parts for every branch (`fan: 'all'`) | repeats, feeds back, or merges; a split shown without `fan: 'all'` |
| `cycle` | loop | steps that repeat around a hub, with an optional way out | happens once |
| `phone` | app on a phone | what a user sees and does in a mobile app: a notification, a checklist ticking off | is a legacy or desktop screen (use `form`) |
| `exchange` | back-and-forth | messages passing between two parties: requests, approvals, handoffs | has one actor, or more than two parties |
| `steps` | sequence, once | numbered process, 2–5 steps | loops, branches, or runs in parallel |
| `features` | peers | 2–4 cards: benefits, capabilities | has an order or a hierarchy |
| `timeline` | dated sequence | milestones or a roadmap | has no dates or phases |
| `prompt` | typed request | a natural-language request typing out, key phrases tagged | — |
| `form` | entry screen | a legacy / terminal entry screen, empty or filling in | — |
| `quote` | voice | a pull quote with attribution (real quotes only) | is paraphrased or invented |
| `end` | sign-off | end card with wordmark/logo | — |

Shapes with no type yet (each is a gap): hierarchy/tree, part-of-whole, matrix/2×2, before→after
transform, many-to-many network, map. Add to this list when you find another.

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
Omit `value` for a pure diagram. A packet travels to the `highlight` branch: routing, each input takes one path.
With `fan: 'all'`, the packet splits at the hub and a copy reaches every branch: one input broken into parts. `glyph`: character in the hub.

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

## phone
```js
S.phone({
  title: 'Habits that stick.',
  points: ['A plan built for you.', 'A nudge at the right moment.', 'Progress you can see.'],
  app: 'Stride', screen: 'Today',
  notification: { title: 'Stride', text: 'Time for your evening stretch.' },
  items: [
    { label: 'Morning walk', sub: 'Sample task' },
    { label: 'Drink water', sub: 'Sample task' },
    { label: 'Evening stretch', sub: 'Sample task', done: false },
  ],
})
```
A phone with an app screen, and `points` (2–3 short lines) beside it carrying the message. The
`notification` slides in at the top and away again, then `items` tick off one by one; `done: false`
leaves an item open. Keep 3–5 items with labels under about 18 characters. `screen` is the screen's
heading, `app` the small label above it. `step` sets seconds between ticks (default 0.7). Mark invented
tasks or names as sample data.

## exchange
```js
S.exchange({
  title: 'Returns without the runaround.',
  parties: [{ label: 'Customer', sub: 'mobile app', initial: 'C' }, { label: 'Support', sub: 'help desk', initial: 'S' }],
  messages: [
    { from: 0, label: 'Return request', sub: 'with a photo' },
    { from: 1, label: 'Approved, or a question' },
    { from: 1, label: 'A friendly nudge', wait: '2 days, no reply' },
    { from: 0, label: 'Label printed', accent: true },
  ],
})
```
Drawn as a conversation: each party has an avatar (`initial`, default the label's first letter) and its
messages arrive as bubbles on its own side (`from: 0` left, `1` right), each after a short typing
indicator. `wait` adds a time-passes pill before a message. Mark the outcome with `accent`. Keep it to
3–5 messages and labels to about 35 characters. `step` sets seconds between messages (default 1.1).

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
`--s-hero --s-h1 --s-h2 --s-body --s-label`, `--font-display --font-body --font-label --font-mono`.

`update()` must be a pure function of `t`: no state carried between frames, no unseeded
`Math.random()`, no `Date.now()`, no CSS transitions or animations. Frames render out of order and in parallel.

## Adding a scene type to the library

When the user chooses to fill a gap for good, so later videos get it too. Done when every item below is
true (`cycle` is the most recent worked example). The skill folder must be the user's own copy, as in
Claude Code. In Claude desktop it resets each chat, so build a one-off there and say the type can be added
from Claude Code.

1. `runtime/scenes.js`: the scene function, built on `M` helpers and brand classes, and added to `window.Scenes`.
2. This file: a row in the type table above (with its shape and wrong-fit cell), its own section with a
   sample-data example and options, and its shape removed from the gaps list.
3. `templates/showcase.html`: one instance, so `showcase` still shows every scene.
4. `README.md`: the scene list and count.
5. Stills of the new scene in both themes, from the showcase and the user's video, checked as in SKILL.md step 4.
