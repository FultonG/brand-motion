# brand-motion

Make on-brand motion-graphics videos from a short storyboard: headlines, counting numbers, charts,
diagrams, AI prompts and UI screens, all rendered to MP4. Every color, font and timing comes from
one `BRANDING.md` file, so every video you make looks like it belongs to the same brand.

It works on its own from the command line, and it is also packaged as an
[Agent Skill](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview), so Claude can
write the storyboard and render the video for you.

## What you get

- **15 scene types:** title, section, stat, bars, columns, line, split, flow, steps, features,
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

1. Edit the `tokens` block in [`BRANDING.md`](BRANDING.md): colors for the dark and light themes, fonts,
   sizes, corner radius and motion timing.
2. Put your font files and logo in `brand-assets/` and reference them from the tokens.
3. Rewrite the prose sections (voice, color use, motion, don'ts). Claude reads them when it writes a
   storyboard for you.
4. Render the `showcase` template to see every scene in your brand.

Need a starting palette? `python3 scripts/palette.py screenshot.png` lists dominant and accent colors.

To keep brands separate, give each project its own `BRANDING.md` and pass it with `--brand`.

## Use with Claude

Copy this folder to wherever your Claude client looks for skills (for example `~/.claude/skills/brand-motion`
for Claude Code), or zip it and upload it as a skill. Then ask something like:

> Make a 30-second launch video for our new scheduling feature using brand-motion. Here are the key numbers: …

Claude picks a template, writes the storyboard in your brand's voice, checks stills and renders the MP4.

## Project layout

```
BRANDING.md          brand tokens + guidelines (example brand: "Oriel", fictional)
SKILL.md             instructions Claude follows
references/          scene reference
runtime/             engine, scene library, base CSS (copied into each project)
templates/           starter storyboards
scripts/             setup.py, render.py, palette.py
brand-assets/        fonts (with their licenses) and logo
```

## Author

Created and maintained by Fulton Garcia.

## Licenses

- Code and docs: MIT, copyright Fulton Garcia, see [LICENSE](LICENSE).
- Bundled fonts: [DM Sans](https://github.com/googlefonts/dm-fonts) and Anonymous Pro, both under the
  SIL Open Font License 1.1. License texts are in `brand-assets/fonts/`.
- The example brand "Oriel", the template stories ("Relay", the deli intake agent and so on) and all
  sample numbers are fictional.
