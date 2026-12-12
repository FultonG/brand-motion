# Brand library: set up and switch brands without touching the skill

Date: 2026-12-11
Status: awaiting approval

## Intent

Someone points an agent at reference material (a website, a brand-guidelines PDF, a logo,
screenshots) and says "use this brand". The agent should be able to set the brand up, save it, and
make every later video in it, without anyone editing the skill's code or files.

Brand setup is a one-time event per brand, with occasional updates ("we changed our accent").
It must work in both **Claude Code** (local, files persist) and **Claude desktop / claude.ai**
(the skill is uploaded as a zip, and each chat runs in a fresh sandbox where `~` does not persist).
The skill is distributed only through GitHub: no marketplace, PyPI or other public listing.

Some users work with several brands (for example an agency with clients) and need to pick which one a
video uses.

Today the brand is already data (the YAML tokens in `BRANDING.md`), so no engine change is needed.
The gaps are UX:

- The "Creating a brand" steps in `SKILL.md` are four loose steps. Everything except color
  extraction (`palette.py`) is left to the agent's judgment: font files and their licenses, the logo,
  contrast, token validity. Agents skip or fumble these steps silently.
- The instructions say to replace the skill's own `BRANDING.md`, which edits the skill. A skill
  update or reinstall would then overwrite the user's brand.
- There is no notion of multiple saved brands or a default.

## Goals

- A guided first-run setup from reference material, ending in a saved, checked brand.
- Brands stored **outside the skill folder**, so updating or reinstalling the skill never touches them.
- Several named brands, one marked as default, chosen by name ("make it for Acme").
- The same brands usable in Claude desktop, by building a personal copy of the skill with the
  brands inside it, which the user uploads to their own account.
- Small updates ("make the accent teal") applied directly, without the full setup flow.
- Mechanical steps (copying assets, validation, the preview card) done by a script, so every agent
  and run gets them right. Judgment (reading references, picking colors, writing voice rules) stays
  with the agent.

## Non-goals

- No change to the runtime, scenes, templates or render pipeline.
- No visual or GUI token editor.
- No interactive terminal wizard (agents can't drive interactive prompts well).
- No automatic scraping or font downloading. The agent uses its own tools to gather references and
  files. The script only works with files already on disk.
- No publishing of the skill or brands anywhere but GitHub. A packaged zip is a private file the
  user uploads to their own Claude account. It is never committed or published.
- No brand rename, delete or version history commands. These are folder operations, and the agent or
  user can do them by hand.

## Anti-goals (would be a failure even if it works)

- A brand gets saved with missing fonts, a missing logo or unreadable contrast, and nobody is told.
- Updating the skill (git pull, reinstall) loses or overwrites a user's brand.
- A user with several brands gets a video in the wrong brand without being told which brand was used.
- Copying another company's identity. The existing rule in `SKILL.md` stays: only use a brand the
  user owns or has rights to.

## Approaches considered

1. **Instructions only.** Rewrite the brand section of `SKILL.md` and let the agent do everything
   with ordinary file operations. Nothing new to maintain, but results vary between agents and runs:
   forgotten font copies, skipped contrast checks.
2. **A small brand tool plus instructions. Chosen.** A new `scripts/brand.py` does the
   mechanical, repeatable parts (create, list, set default, show card, check). `SKILL.md` describes
   the flow and the judgment calls. Chosen because the steps that silently go wrong today become
   pass/fail checks, and the steps that need taste stay with the agent.
3. **Interactive wizard.** A terminal Q&A for each value. Good for people without an agent, but works
   against the goal of agents doing this.

## Decided design

### Where brands live

```
~/.brand-motion/
  config.yaml                     # default: acme   (always per-user, here)
  brands/                         # or $BRAND_MOTION_HOME/brands if set
    acme/
      BRANDING.md                 # same format as today's BRANDING.md
      fonts/...                   # font files + their license texts
      logo.svg
    oriel/
      ...
```

- A brand is a folder: `BRANDING.md` plus its assets. Asset paths in the tokens are relative to that
  `BRANDING.md`, which is how `setup.py` already resolves them.
- `BRAND_MOTION_HOME` overrides where `brands/` lives so a team can keep brands in a shared drive
  or git repo. *(Builder call)* The default stays per-user in `~/.brand-motion/config.yaml`, so one
  person's `brand.py use` never changes a teammate's default or churns a shared repo.
- *Bundled brands.* A packaged skill (see `package` below) carries brands in `<skill>/brands/`
  with a `<skill>/brands/config.yaml`. These are used when the user-level library has no brands,
  which is the normal case in a desktop sandbox. In the GitHub repo, `brands/` is in `.gitignore` so
  personal brands are never committed by accident.
- The skill's own `BRANDING.md` (Oriel) stays in place as the example, and as the fallback when no
  brands exist.

### Brand resolution (used by `setup.py` and `brand.py`)

In order:

1. `--brand <value>`. If the value is a path to an existing file or folder, use it (a folder means
   `<folder>/BRANDING.md`). Otherwise treat it as a brand name under `brands/`. If the name doesn't
   exist, error and list the available names.
2. *(Builder call)* The brand recorded in the project. On every run `setup.py` writes
   `brand/source.yaml` in the project (`name:` for a library brand, or `path:` for a file). A re-run
   without `--brand` uses that record, so a project made "for Acme" stays Acme even after the default
   changes. An explicit `--brand` overrides the record and replaces it.
3. The default from `config.yaml` (the user-level one, or the bundled one when the brands come
   from `<skill>/brands/`).
4. *(Builder call)* If brands exist but there's no usable default (`config.yaml` is missing, or it
   names a brand folder that was deleted), exit with an error that lists the brands and says to pass
   `--brand` or run `brand.py use`. Never fall back to Oriel silently in this case.
5. The skill's bundled `BRANDING.md` (Oriel), only when no brands exist at all (neither user-level
   nor bundled). Output is then
   unchanged from today.

`setup.py` always prints which brand it used and where it came from, so a wrong-brand video is never
silent.

### `scripts/brand.py` commands

| command | does |
|---|---|
| `list` | brand names, display `name` from tokens, default marked, root path shown |
| `new <name> [--from <path>]` | creates `brands/<name>/` from the skill's `BRANDING.md` skeleton (with its fonts, so it's valid immediately; `name` and `wordmark` are set to `<name>`), or imports an existing `BRANDING.md` and the assets it references from `--from`. Refuses if the name exists. Becomes default if it's the first brand. Prints the folder path to edit. |
| `use <name>` | sets the default in `config.yaml` |
| `path [<name>]` | prints the brand's `BRANDING.md` path (default brand if omitted), for the agent to edit |
| `check [<name>]` | validates and exits non-zero on errors (see below) |
| `package [<name>...] [--out <zip>]` | builds `brand-motion-skill.zip`: a copy of the skill (excluding `.git`, `docs/`, renders and caches) with the named brands (default: all) copied into `brands/`, and the current default written to `brands/config.yaml`. Runs `check` on each brand first and refuses on errors. Prints the zip path and a one-line note on uploading it in Claude desktop (Settings → Capabilities → Skills). Works inside a desktop sandbox too, so a chat that updates a brand can hand back a fresh zip. |
| `show [<name>] [--out <png>]` | runs `check`, then renders the brand card to a PNG and prints its path |

Names are lowercase slugs (`a-z`, `0-9`, `-`).

### `check` rules

Errors (fail):
- No YAML tokens block, missing required keys (`colors`, `type`, `motion`, `format`), or a theme
  missing any of `bg fg muted line panel accent neutral`.
- A color that isn't a valid hex value.
- A font `file` or the `logo` file that doesn't exist.
- `fg` on `bg` below 4.5:1 contrast in either theme.

Warnings (pass, but reported):
- `muted` or `accent` on `bg` below 3:1 in either theme.
- A bundled font with no license file (`*OFL*`, `*LICENSE*`, `*license*`) in the same folder.
- A font family used by `display`, `label` or `mono` that is neither bundled nor installed (reuse
  `setup.py`'s `check_fonts` logic). *(Builder call)* Add a macOS fallback when `fc-list` is absent:
  scan font file names in `~/Library/Fonts`, `/Library/Fonts` and `/System/Library/Fonts`. This only
  adds warnings, and output is unchanged.
- *(Builder call)* `logo: null`. A wordmark-only brand is allowed, but `check` says so, so nobody
  ships without a logo by accident.
- *(Builder call)* The brand is still the unfilled skeleton: its `dark` and `light` colors are
  identical to the skill's Oriel. This catches a setup that stopped halfway.

### The brand card

One 1920×1080 still showing:
- the brand name and logo or wordmark
- both themes' swatches with their token names
- display, body, label and mono type samples
- a sample headline and stat in the brand's styling

It's built as a new template, `templates/brand-card.html`, that uses the existing runtime and brand
CSS. `show` sets up a temporary project with it and calls `render.py --stills` for one frame. The
template is excluded from `setup.py --list-templates`, so it isn't offered as a storyboard.

### The agent flow (written into `SKILL.md`)

**Picking a brand for a video:**
- Use the brand the user names.
- Otherwise use a project-local `BRANDING.md` if one is attached or present.
- Otherwise use the default.
- If there is no default and several brands exist, ask.
- Say which brand is being used when starting a video.

**First-time setup from references:**
1. Gather the references. Run `palette.py` on images or video, and read guidelines and sites.
2. `brand.py new <name>`. If this is the user's own brand and other brands exist, ask whether it
   should become the default.
3. Fill in the tokens and prose in the printed `BRANDING.md`. Put font files (with licenses) and the
   logo in the brand folder.
4. In `BRANDING.md`, add a short `## Sources` section listing which values came from the references
   and which were guessed, so later updates know what is authoritative.
5. `brand.py show <name>`. Show the user the card, with a short found/guessed summary in the message.
   Iterate until they approve.
6. Render the `showcase` template with the brand as the final check.

**Small updates** ("make the accent teal", "new logo"):
1. Edit the brand's `BRANDING.md` or assets directly.
2. Run `brand.py check`.
3. Show the card. There's no approval step before applying.
4. Mention that existing video projects pick up the change on the next `setup.py` run.

**"What brands do I have?":** `brand.py list`. It shows whether brands come from the user library
or are bundled.

**Claude desktop / claude.ai:**
- **Setup:** run setup in either place, then `brand.py package`. The user uploads the zip once,
  replacing the plain skill.
- **Updates in a desktop chat:** the agent edits the bundled brand in the sandbox, renders the card,
  then runs `brand.py package` and hands the zip back. The agent says plainly that the change lasts
  only for this chat until the user re-uploads the zip.
- In Claude Code, `package` is optional. It's only needed to move brands to desktop.

### Docs to update

- `SKILL.md`: rewrite "Pick the brand", "Changing the brand of an existing video", "Creating a brand"
  around the commands above. Add `brand.py` to the Files list.
- `README.md`: rewrite "Make it your brand" around `brand.py new` / `show` / `use`, and mention
  `BRAND_MOTION_HOME`. In "Use with Claude", add the desktop path: set up the brand, run
  `brand.py package`, then upload the zip.
- `.gitignore`: add `brands/` and `brand-motion-skill.zip`.
- `BRANDING.md` header: point to `brand.py new` instead of "edit this file to rebrand".

## Constraints

- Python 3.9+ and existing dependencies only (playwright, pyyaml, pillow). No new packages.
- Non-interactive. Every command takes arguments and never prompts, so agents can run it.
- Backward compatible. `setup.py --brand path/to/BRANDING.md` keeps working exactly as today, and
  with no brands set up, output is unchanged (Oriel).

## Left to the builder

- Exact layout and styling of the brand card, within the brand's own tokens and the existing
  BRANDING.md rules (no gradients or shadows, and so on).
- Where the shared resolution code lives (for example a small `scripts/brands_lib.py` imported by
  both scripts, or `brand.py` importing from `setup.py`).
- `config.yaml` format details beyond `default:`.
- How to test. The repo has no tests today. At minimum, a smoke run of every command against a
  temp `BRAND_MOTION_HOME`, plus `check` on deliberately broken brands.
