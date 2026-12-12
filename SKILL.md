---
name: brand-motion
description: Make on-brand animated explainer videos (motion graphics with headlines, counting stats, charts, diagrams, prompts and UI screens) rendered to MP4 and styled from a BRANDING.md. Use for product launches, AI agent demos, results recaps, explainers and social clips in a consistent brand style.
---

# Brand motion

Builds short motion-graphics videos (typically 20–60 s) from a storyboard of ready-made scenes.
Every visual decision comes from `BRANDING.md`, so all videos for one brand look and move alike.

How it works: the video is one HTML page (`video.html`) whose scenes are pure functions of time.
`scripts/render.py` steps through it frame by frame in headless Chrome and encodes MP4 with ffmpeg.

Requirements: Python 3.9+, `pip install -r requirements.txt` (playwright, pyyaml, pillow),
Chrome or `playwright install chromium`, and ffmpeg.

## Files

- `BRANDING.md` — brand tokens (YAML block, machine-read) plus voice/color/motion rules (prose). Read it fully before writing a storyboard.
- `references/scenes.md` — all 15 scene types with options, and how to write a custom scene. Read before writing `video.html`.
- `templates/` — starter storyboards: `agent-demo`, `product-launch`, `results-report`, `how-it-works`, `showcase` (every scene, for checking a brand).
- `runtime/` — engine (`motion.js`), scene library (`scenes.js`), base CSS. Copied into each project; don't edit per video.
- `brand-assets/` — fonts (SIL OFL, licenses included) and logo for the brand.
- `scripts/setup.py` — creates a project from a template and compiles BRANDING tokens to CSS.
- `scripts/render.py` — stills or full MP4.
- `scripts/palette.py` — pulls colors from reference images or video to seed a new brand.

`SKILL_DIR` below means this skill's folder.

## Workflow

### 1. Pick the brand
Use, in order: a `BRANDING.md` the user attached or that sits in their project; otherwise the one in
this skill. The shipped one is the fictional "Oriel" example. If the user has a brand of their own,
build theirs first (see "Creating a brand") rather than shipping videos in the example brand.

### 2. Write the storyboard before any code
From the user's material, write a scene list (`# · type · headline · data · ~seconds`) and show it
to them if the story is non-trivial. Follow the BRANDING voice rules: one message per scene, short
headlines, outcome first. Start from the closest template:

| template | arc |
|---|---|
| `agent-demo` | pain (form, empty) → one prompt (prompt) → how the agent works (flow) → result (form, filling) → impact (bars) → end |
| `product-launch` | hook (title) → the problem (stat) → what's new (section, features) → setup (steps) → customer voice (quote) → end |
| `results-report` | hook → headline number (stat) → trend (line) → breakdown (bars, columns) → health (split) → roadmap (timeline) → end |
| `how-it-works` | question (title) → process (steps) → system (flow) → benefits (features) → end |

Use only numbers and quotes the user gave you. If a draft needs placeholders, label them as sample data
on screen and tell the user. Keep 3–5 s per scene.

### 3. Set up the project
```bash
python3 SKILL_DIR/scripts/setup.py --list-templates
python3 SKILL_DIR/scripts/setup.py --out my_video --template agent-demo [--brand path/to/BRANDING.md]
```
Edit `my_video/video.html`: replace the template's scenes with the real storyboard
(`references/scenes.md` for options). Prefer built-in scene types; write a custom scene only when none
fits, using brand classes and variables.

### 4. Check stills, then render once
```bash
python3 SKILL_DIR/scripts/render.py my_video/video.html --stills          # one frame near the end of each scene
python3 SKILL_DIR/scripts/render.py my_video/video.html --stills 3.1,9.4  # mid-animation checks
```
Look at every still (tile them with ffmpeg, e.g. `-vf "scale=640:-1,tile=3x3"`). Check for overlapping
or clipped text, unbalanced empty areas, wrong numbers, and more than one accented thing per scene.
Fix, re-check, then render:
```bash
python3 SKILL_DIR/scripts/render.py my_video/video.html --out my_video/video.mp4 [--audio track.mp3]
```
Rendering runs at roughly real time on 2 cores at 1080p. After edits, re-render only the changed scenes with
`--scenes id1,id2`; the others are reused from `video_scenes/`.

### 5. Deliver
Send the MP4, and offer the stills as a storyboard or thumbnails. `video.html` also opens in any browser as
a scrubbable preview (space = play/pause); add `?t=4.2` to freeze a frame.

## Changing the brand of an existing video
Edit BRANDING.md, re-run `setup.py` with the same `--out` (it refreshes the runtime and brand CSS and
leaves `video.html` alone), then render again.

## Creating a brand
From a reference (website, deck, screenshots, logo, video):
1. `python3 SKILL_DIR/scripts/palette.py ref.png` (or a video) for dominant and accent colors; also look at it yourself.
2. Copy `BRANDING.md` into the user's project (or replace the skill's copy if this becomes their default) and fill in the tokens:
   `bg`, `fg`, `muted`, `line`, `panel`, `accent` and `neutral` for the dark and light themes (use a darker accent on light backgrounds for contrast).
   For fonts, bundle font files in `brand-assets/fonts/` under `type.fonts`, and include the font's license. Only use fonts whose license allows redistribution if the brand will be shared.
   Put the logo, ideally an SVG, in `brand-assets/` and set `logo`.
3. Rewrite the prose sections (voice, color use, motion, don'ts) to match the brand.
4. Render the `showcase` template with the new brand and show the stills for approval before making real videos.
Don't copy another company's identity (logo, distinctive palette, typeface, layouts or copy) unless the user owns it or has the rights to it.

## Gotchas
- Fonts must exist where rendering happens. Web-font URLs may not load, so bundle the files. `setup.py` warns when a family is missing.
- `update(t)` must be deterministic (no `Date.now`, unseeded random numbers or CSS transitions).
- Scene durations auto-fit the animation plus hold time. Set `dur` only to sync with music or voiceover.
- Vertical and square formats: change `format` in BRANDING.md. The layouts are tuned for 16:9, so check the stills carefully.
