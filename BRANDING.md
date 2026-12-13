# Branding guideline

This file is the single source of truth for how every video looks and moves. The `tokens` block is
read by `scripts/setup.py` and compiled to CSS variables, so every render stays consistent. The prose
sections guide the creative decisions tokens can't capture: wording, emphasis, what to avoid.

This file is the example brand and the skeleton for new ones. To make your own brand, run
`python3 scripts/brand.py new <name>`: it creates a copy in your brand library (outside the skill) for
you to edit. A project can also point at its own `BRANDING.md` with `--brand`.

> The values below describe **Oriel**, a fictional example brand: deep indigo and soft lavender
> with a coral accent, bold geometric type, rounded shapes. Replace them with your own.

## Tokens

```yaml
name: Oriel
wordmark: oriel              # shown when no logo file is set
logo: null                   # e.g. brand-assets/logo.svg

format:
  width: 1920
  height: 1080
  fps: 30

colors:
  dark:
    bg: "#16163f"            # deep indigo
    fg: "#f6f4ff"
    muted: "#9d9cc9"
    line: "#2f2f6b"
    panel: "#202057"
    accent: "#ff8a5c"        # coral, as used on dark scenes
    neutral: "#4b4b8c"       # baseline / "before" values
  light:
    bg: "#f4f2ff"            # soft lavender
    fg: "#18183f"
    muted: "#6c6b99"
    line: "#dcd8f5"
    panel: "#e9e6fc"
    accent: "#e2552c"        # deeper coral for contrast on light
    neutral: "#bcb9de"

type:
  display:                   # headlines, numbers, card titles
    family: "DM Sans"
    weight: 700
    tracking: "-0.035em"
  body:
    weight: 500              # supporting text; add family: to use a different face than display
  label:                     # small captions, axes, tags
    family: "DM Sans"
    weight: 600
    tracking: "0.12em"
    uppercase: true
  mono:                      # code, terminals, legacy screens
    family: "Anonymous Pro"
  sizes:                     # px at 1920x1080
    hero: 230
    h1: 132
    h2: 64
    body: 34
    label: 18
  fonts:                     # bundled, SIL Open Font License (see brand-assets/fonts/*-OFL.txt)
    - { family: "DM Sans", file: "brand-assets/fonts/DMSans-Variable.ttf", weight: "100 1000" }
    - { family: "Anonymous Pro", file: "brand-assets/fonts/AnonymousPro-Regular.ttf", weight: 400 }

layout:
  margin: 104                # outer safe margin, px
  radius: 22                 # cards and panels
  radius_small: 8            # bars, chips
  motif: dot                 # section-card motif shape: dot | square

motion:
  enter: 0.75                # seconds for an element to animate in
  stagger: 0.07              # delay between siblings
  ease: out-expo             # out-cubic | out-quart | out-expo | in-out-cubic | out-back
  rise: 40                   # px elements travel upward while fading in
  scene: 3.2                 # default seconds per scene
  hold: 0.9                  # min seconds a finished scene stays still
  transition: fade           # cut | fade
  transition_duration: 0.4
  theme_rhythm: alternate    # alternate | dark | light
```

## Voice

- Write headlines like a confident friend explaining something: plain words, sentence case, at most
  about eight words. Questions are welcome ("What if ordering took one sentence?").
- One message per scene. A scene that needs two ideas becomes two scenes.
- Lead with the outcome, then the proof. Keep units and methods in the small labels.
- No jargon unless the audience uses it daily.

## Color use

- Alternate indigo and lavender scenes to give the story a rhythm. Never use coral as a background.
- Coral marks exactly one thing per scene: the hero number, the path that matters, "us".
- Comparison or "before" values use `neutral`. Supporting text uses `muted`.

## Typography

- Headlines in DM Sans Bold with tight tracking; body text in DM Sans Medium.
- Labels are small uppercase DM Sans SemiBold with wide tracking, in `muted`.
- Monospace (Anonymous Pro) is only for things that are literally code, terminals or legacy screens.
- Left-align at the margin. Center only on the end card.

## Motion

- Elements glide up and fade in with a quick start and soft landing (out-expo); siblings stagger.
- Numbers count, bars grow from their baseline, lines draw left to right, dots pop in slightly.
- Scenes cross-fade. Each scene holds still for a beat once everything has arrived.
- No spinning, shaking, zooming or 3D.

## Logo

- End card: wordmark or logo centered, with an optional small label above it.
- `corner_logo: true` adds a small mark top-right on chart scenes; use it sparingly.

## Don'ts

- No stock photos, emoji, gradients or drop shadows.
- No colors outside the tokens; a third data series uses `muted`.
- No invented data or testimonials. Placeholder numbers must be labeled as sample data.
