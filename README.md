# brand-motion

![brand-motion intro: a storyboard becomes an on-brand video](media/intro/intro.gif)

Make on-brand motion-graphics videos from a short storyboard: headlines, counting numbers, charts,
diagrams, AI prompts and UI screens, all rendered to MP4. Every color, font and timing comes from
one `BRANDING.md` file, so every video you make looks like it belongs to the same brand.

It works on its own from the command line, and it is also packaged as an
[Agent Skill](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview), so Claude can
write the storyboard and render the video for you.

## What you get

- **18 scene types:** title, section, stat, bars, columns, line, split, flow, cycle, exchange, phone, steps, features,
  timeline, prompt, form (legacy screen), quote and end card. Each one takes plain data, for example
  `{ label: 'Search', value: 27 }`, and animates it the same way every time.
- **5 starter templates:** `agent-demo`, `product-launch`, `results-report`, `how-it-works`, and
  `showcase` (every scene, for checking a brand).
- **A brand file:** YAML tokens for colors, type, spacing and motion, plus written guidance on voice
  and usage. Change the brand once and re-render.
- **Deterministic rendering:** every frame is a pure function of time, so renders are repeatable,
  scenes render in parallel, and you can re-render just the scenes you changed.

## Quick start

Requires Python 3.9+, ffmpeg, and Chrome or Chromium.

```bash
pip install -r requirements.txt
playwright install chromium            # skip if Chrome is already installed

python3 scripts/setup.py --list-templates
python3 scripts/setup.py --out my_video --template product-launch
python3 scripts/render.py my_video/video.html --stills      # check a frame from each scene
python3 scripts/render.py my_video/video.html --out my_video/video.mp4
```

Then edit `my_video/video.html` and replace the template's scenes with your story. Open it in a
browser for a live, scrubbable preview (space toggles play).

```js
Video
  .add(S.title({ lines: ['Meet Relay.', 'Email that sorts itself.'], accent: [0] }))
  .add(S.stat({ value: 48, prefix: '+', suffix: '%', label: 'weekly active teams.' }))
  .add(S.bars({ title: 'Where teams came from.', max: 50, suffix: '%',
    rows: [{ label: 'Word of mouth', value: 41, color: 'accent' }, { label: 'Search', value: 27 }] }))
  .add(S.end({ title: 'Relay', kicker: 'Available today from' }));
Video.start();
```

See [`references/scenes.md`](references/scenes.md) for every scene type and its options, plus how to
write your own scenes.

## Make it your brand

Brands are saved outside the skill, in `~/.brand-motion/brands/`, so updating this repo never touches them.

```bash
python3 scripts/brand.py new acme              # creates ~/.brand-motion/brands/acme/ and prints its path
# edit that BRANDING.md: colors, fonts, type, voice. Put font files and a logo in the same folder.
python3 scripts/brand.py show acme             # checks the brand, renders a brand card PNG
python3 scripts/brand.py use acme              # make it the default
python3 scripts/setup.py --out my_video --template product-launch --brand acme
```

- `brand.py new acme --from path/to/BRANDING.md` imports an existing brand and its assets instead (then run `brand.py check`/`show`; it prints any problems and exits 1 on errors).
- `brand.py list` shows your brands, `brand.py check acme` validates one (contrast, fonts, logo).
- Without `--brand`, a project reuses the brand it was made with, then the default. With no brands at
  all you get the example brand, Oriel.
- To share brands with a team, point `BRAND_MOTION_HOME` at a shared folder or git repo. Brands go in
  its `brands/` folder. Each person keeps their own default.
- Need a starting palette? `python3 scripts/palette.py screenshot.png` lists dominant and accent colors.

The repo's own [`BRANDING.md`](BRANDING.md) is the Oriel example and the skeleton `new` copies.

## Use with Claude

Copy this folder to wherever your Claude client looks for skills (for example `~/.claude/skills/brand-motion`
for Claude Code), or zip it and upload it as a skill. Then ask something like:

> Make a 30-second launch video for our new scheduling feature using brand-motion. Here are the key numbers: …

Claude picks a template, writes the storyboard in your brand's voice, checks stills and renders the MP4.
Give it a website, guidelines PDF or logo and ask it to set up your brand first.

**Claude desktop / claude.ai.** Each chat starts in a fresh sandbox, so brands have to ride inside the
skill. Set up the brand (in Claude Code or in a chat), then build a personal copy of the skill:

```bash
python3 scripts/brand.py package --out brand-motion-skill.zip
```

Upload the zip in Settings, Capabilities, Skills. It is a private file for your own account, so don't
publish it. A chat can change a brand and hand back a fresh zip, but the change lasts only for that
chat until you upload it.

## Project layout

```
BRANDING.md          example brand "Oriel" (fictional) and the skeleton for new brands
SKILL.md             instructions Claude follows
references/          scene reference
runtime/             engine, scene library, base CSS (copied into each project)
templates/           starter storyboards
scripts/             setup.py, render.py, brand.py, palette.py
brand-assets/        fonts (with their licenses) and logo for the example brand
tests/               unit tests (python3 -m unittest discover -s tests)
```

## Author

Created and maintained by Fulton Garcia.

## Licenses

- Code and docs: MIT, copyright Fulton Garcia, see [LICENSE](LICENSE).
- Bundled fonts: [DM Sans](https://github.com/googlefonts/dm-fonts) and Anonymous Pro, both under the
  SIL Open Font License 1.1. License texts are in `brand-assets/fonts/`.
- The example brand "Oriel", the template stories ("Relay", the deli intake agent and so on) and all
  sample numbers are fictional.
