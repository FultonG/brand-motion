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

- `BRANDING.md` — the example brand ("Oriel") and the skeleton for new ones: tokens (YAML block, machine-read) plus voice/color/motion rules (prose). Read the active brand's `BRANDING.md` fully before writing a storyboard.
- `references/scenes.md` — all 15 scene types with options, and how to write a custom scene. Read before writing `video.html`.
- `templates/` — starter storyboards: `agent-demo`, `product-launch`, `results-report`, `how-it-works`, `showcase` (every scene, for checking a brand).
- `runtime/` — engine (`motion.js`), scene library (`scenes.js`), base CSS. Copied into each project; don't edit per video.
- `brand-assets/` — fonts (SIL OFL, licenses included) and logo for the example brand.
- `brands/` — only in a packaged skill: the user's brands, baked in for Claude desktop.
- `scripts/setup.py` — creates a project from a template and compiles BRANDING tokens to CSS.
- `scripts/render.py` — stills or full MP4.
- `scripts/brand.py` — the brand library: list, create, check, preview and package brands.
- `scripts/brandlib.py` — shared brand logic used by `setup.py` and `brand.py`. Don't call it directly.
- `scripts/palette.py` — pulls colors from reference images or video to seed a new brand.

`SKILL_DIR` below means this skill's folder.

## Workflow

### 1. Pick the brand
Brands live in the user's library (`~/.brand-motion/brands/`, or `$BRAND_MOTION_HOME/brands`), outside this skill, so updating the skill never touches them. A packaged skill carries its brands in `brands/`. Use, in order:
1. The brand the user names: `--brand <name>`.
2. A `BRANDING.md` the user attached or that sits in their project: `--brand path/to/BRANDING.md`.
3. The default brand (`python3 SKILL_DIR/scripts/brand.py list` marks it with `*`).

If there is no default and several brands exist, ask which one. If no brands exist, `setup.py` uses the fictional "Oriel" example. If the user has a brand of their own, set it up first (see "Creating a brand") rather than shipping videos in Oriel.
Say which brand you are using when you start a video. `setup.py` also prints it and where it came from.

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
python3 SKILL_DIR/scripts/setup.py --out my_video --template agent-demo [--brand <name or path/to/BRANDING.md>]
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
A project remembers its brand (`brand/source.yaml`), so a project made for Acme stays Acme even if the default changes. To switch, re-run `setup.py` with the same `--out` and a new `--brand` (it refreshes the runtime and brand CSS and leaves `video.html` alone), then render again.

## Creating a brand
Don't copy another company's identity (logo, distinctive palette, typeface, layouts or copy) unless the user owns it or has the rights to it.

### First-time setup from references (website, guidelines PDF, logo, screenshots, video)
1. Gather the references. Run `python3 SKILL_DIR/scripts/palette.py ref.png` on images or video, and read any guidelines or site yourself.
2. `python3 SKILL_DIR/scripts/brand.py new <name>` (lowercase letters, digits, hyphens). It prints the brand folder. If this is the user's own brand and other brands exist, ask whether it should become the default (`brand.py use <name>`); the first brand becomes the default automatically.
3. Fill in the tokens and prose in the printed `BRANDING.md`: `bg`, `fg`, `muted`, `line`, `panel`, `accent` and `neutral` for the dark and light themes (use a darker accent on light backgrounds for contrast), then rewrite the voice, color, motion and don'ts sections. Put font files (with their licenses) and the logo, ideally an SVG, in the brand folder and reference them from `type.fonts` and `logo`. Only bundle fonts whose license allows redistribution.
4. Add a short `## Sources` section to `BRANDING.md` listing which values came from the references and which you guessed, so later updates know what is authoritative.
5. `python3 SKILL_DIR/scripts/brand.py show <name>` runs `check` and renders a brand card PNG. Show the user the card with a short found/guessed summary in your message. Iterate until they approve.
6. Render the `showcase` template with the brand (`setup.py --out brand_check --template showcase --brand <name>`) as the final check.

`check` must pass. It fails on bad tokens, missing font or logo files, and `fg` on `bg` below 4.5:1, and it warns about fonts without a license, low-contrast `muted` or `accent`, a missing logo, and a brand that is still the unfilled skeleton.

### Small updates ("make the accent teal", "new logo")
1. Edit the brand's `BRANDING.md` or assets directly (`brand.py path <name>` prints the file).
2. `python3 SKILL_DIR/scripts/brand.py check <name>`.
3. `brand.py show <name>` and show the card. No approval step before applying.
4. Tell the user existing video projects pick up the change on their next `setup.py` run.

### Listing brands
`python3 SKILL_DIR/scripts/brand.py list` shows each brand, the default, and whether the library is the user's or bundled in this skill.

### Claude desktop / claude.ai
Each chat runs in a fresh sandbox where `~` does not persist, so brands travel inside the skill.
- Setup: do first-time setup in either place, then `python3 SKILL_DIR/scripts/brand.py package [<name>...] [--out brand-motion-skill.zip]`. The user uploads the zip once (Settings, Capabilities, Skills), replacing the plain skill. It includes all brands and the default unless you name some. It refuses brands that fail `check`.
- Updates in a desktop chat: edit the bundled brand, show the card, run `brand.py package`, and hand back the zip. Say plainly that the change lasts only for this chat until the user re-uploads the zip.
- In Claude Code, `package` is optional. Use it only to move brands to desktop. The zip is a private file for the user's own account; never commit or publish it.

## Gotchas
- In a desktop sandbox the skill folder may be read-only, and `package` uses the user library as soon as it has any brand, ignoring the bundled ones. So before editing, copy every bundled brand into the user library, not just the one you are changing, and restore the default (note it from `brand.py list`, the `*` line, first):
  ```bash
  python3 SKILL_DIR/scripts/brand.py list
  for d in SKILL_DIR/brands/*/; do python3 SKILL_DIR/scripts/brand.py new "$(basename "$d")" --from "$d"; done
  python3 SKILL_DIR/scripts/brand.py use <previous default>
  python3 SKILL_DIR/scripts/brand.py list    # confirm every brand and the default are there
  ```
  Then edit the copy and run `package`.
- Fonts must exist where rendering happens. Web-font URLs may not load, so bundle the files. `setup.py` warns when a family is missing.
- `update(t)` must be deterministic (no `Date.now`, unseeded random numbers or CSS transitions).
- Scene durations auto-fit the animation plus hold time. Set `dur` only to sync with music or voiceover.
- Vertical and square formats: change `format` in BRANDING.md. The layouts are tuned for 16:9, so check the stills carefully.
