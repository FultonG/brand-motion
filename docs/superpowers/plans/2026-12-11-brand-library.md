# Brand Library Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let agents set up, pick, check, preview and package named brands stored outside the
skill, with no code changes needed per brand.

**Architecture:** A new shared module `scripts/brandlib.py` holds every rule: storage paths, brand
resolution, config, validation and contrast. `scripts/brand.py` is a thin non-interactive CLI over
it. `scripts/setup.py` switches to `brandlib.resolve()` and records the brand it used in each
project. A hidden `templates/brand-card.html` renders the preview card through the existing
`setup.py` → `render.py` pipeline. The docs (`SKILL.md`, `README.md`, `BRANDING.md`) describe the
agent flow.

**Tech Stack:** Python 3.9+, pyyaml, pillow, playwright (all already in `requirements.txt`),
stdlib `unittest` for tests (no new packages).

**Spec:** `docs/superpowers/specs/2026-12-11-brand-library-design.md`

## Global Constraints

- Python 3.9+. Existing dependencies only (playwright, pyyaml, pillow). No new packages, so tests
  use stdlib `unittest`.
- Non-interactive. Every command takes arguments and never prompts.
- Backward compatible. `setup.py --brand path/to/BRANDING.md` works exactly as today. With no
  brands anywhere, the output is unchanged (Oriel).
- User library root: `~/.brand-motion/`. Brands live in `$BRAND_MOTION_HOME/brands` if that
  variable is set, else `~/.brand-motion/brands`. The user default is always in
  `~/.brand-motion/config.yaml` (key `default:`).
- Bundled library: `<skill>/brands/` with `<skill>/brands/config.yaml`. It's used only when the
  user library has no brands.
- Brand names match `^[a-z0-9][a-z0-9-]*$`.
- Required theme keys: `bg fg muted line panel accent neutral`. Required top-level token keys:
  `colors type motion format`.
- Contrast: `fg`/`bg` < 4.5 is an error. `muted`/`bg` or `accent`/`bg` < 3.0 is a warning. Both
  themes are checked.
- `setup.py` always prints the brand used and where it came from.
- Personal brands are never committed. `.gitignore` gets `brands/` and `brand-motion-skill.zip`.
- Tests run with `python3 -m unittest discover -s tests -v`. Each test isolates itself with a
  temp `HOME` and `BRAND_MOTION_HOME` (via `unittest.mock.patch.dict(os.environ, ...)`) and patches
  `brandlib.bundled_dir` to a temp folder. No test may touch the real `~/.brand-motion` or
  `<skill>/brands`.

## Review Focus

1. **`BRAND_MOTION_HOME` points to a folder that doesn't exist yet.** `list` shows no brands, and
   `new` creates the folder. Neither crashes. (Task 4 test
   `test_new_creates_missing_library_root`.)
2. **The user types a display name as the brand name** (`brand.py new "Acme Co"`). Refuse with
   exit code 2, a message suggesting `acme-co`, and nothing written. (Task 4 test
   `test_new_rejects_bad_name`.)
3. **A project's recorded brand was deleted**, then `setup.py` is re-run on that project. Error
   naming the missing brand and telling the user to pass `--brand`. Don't silently pick the
   default. (Task 3 test `test_rerun_with_deleted_recorded_brand_errors`.)
4. **Colors written in shorthand or as YAML non-strings** (`#fff`, unquoted). Accept 3- or 6-digit
   hex. Anything else (`rgb(...)`, `teal`) is an error naming the token. (Task 2 test
   `test_check_hex_forms`.)
5. **`package` when no brands exist**, or a named brand doesn't exist. Error and exit non-zero,
   with no zip written. (Task 6 test `test_package_without_brands_errors`.)

---

### Task 1: `brandlib` core (paths, names, config, resolution)

**Files:**
- Create: `scripts/brandlib.py`
- Create: `tests/test_brandlib.py`, `tests/helpers.py`

**Interfaces:**
- Produces (all in `scripts/brandlib.py`):
  - `SKILL: Path`, the skill root (`Path(__file__).resolve().parent.parent`)
  - `class BrandError(Exception)`, which carries a user-facing message
  - `user_root() -> Path`, which returns `Path.home() / ".brand-motion"`
  - `library_dir() -> Path`
  - `bundled_dir() -> Path`, which returns `SKILL / "brands"`
  - `active_library() -> tuple[Path, Path, str]`, which returns `(brands_dir, config_file, kind)`,
    where `kind` is `"user"` or `"bundled"`. It returns user if the user library has ≥1 brand,
    else bundled if that has ≥1, else user.
  - `list_brands(brands_dir: Path) -> list[str]`: sorted names of subfolders containing
    `BRANDING.md`. Returns `[]` if the folder is missing.
  - `valid_name(name: str) -> bool`
  - `slugify(text: str) -> str`, for the suggestion in error messages
  - `read_default(config_file: Path) -> str | None`
  - `write_default(config_file: Path, name: str) -> None`, which creates parent folders
  - `load_tokens(md: Path) -> dict`, moved from `setup.py`. It raises `BrandError` instead of
    `sys.exit`, with the same messages.
  - `@dataclass Resolved: md: Path; name: str | None; origin: str`, where `origin` is one of
    `"path" "name" "project" "default" "fallback"`
  - `resolve(value: str | None, project: Path | None = None) -> Resolved`
- `tests/helpers.py`:
  - `isolated_env()`, a context manager that yields an object with `.home`, `.lib` (the
    `BRAND_MOTION_HOME`) and `.bundled` temp paths. It sets the env vars and patches
    `brandlib.bundled_dir` for the duration.
  - `make_brand(brands_dir, name, **color_overrides) -> Path`, which copies the skill's
    `BRANDING.md` and fonts into `brands_dir/name/` and returns its `BRANDING.md`. It's used by
    every later test file.

`resolve()` order, from the spec (exact):
1. `value` given. If `Path(value)` is an existing file, use it. If it's an existing folder, use
   `<folder>/BRANDING.md` (raise if that file is missing). Origin is `"path"`. Otherwise, if
   `valid_name(value)` and the name is in the active library, origin is `"name"`. Otherwise raise
   `BrandError("unknown brand '<value>'. Available: a, b")` (or `"No brands set up yet"`).
2. `project/brand/source.yaml` exists. It holds `name: x` or `path: /abs`. Resolve that the same
   way, with origin `"project"`. If the recorded brand is missing, raise `BrandError`. The message
   includes the recorded value and `pass --brand <name|path> to choose one`.
3. The active library's default is set and exists. Origin is `"default"`.
4. Brands exist but there's no usable default. Raise `BrandError`. The message lists the brands and
   says `pass --brand or run brand.py use <name>`.
5. No brands exist. Use `SKILL / "BRANDING.md"`, origin `"fallback"`.

- [ ] **Step 1: Write the failing tests** in `tests/test_brandlib.py`:
  - `test_fallback_when_no_brands`: `resolve(None).origin == "fallback"`, and `.md` is the skill's
    `BRANDING.md`.
  - `test_name_resolves_in_user_library`: `make_brand(lib/"brands","acme")`. Then
    `resolve("acme")` gives `name == "acme"` and `origin == "name"`.
  - `test_path_wins_over_name`: a file path argument gives origin `"path"`.
  - `test_unknown_name_lists_available`: `assertRaisesRegex(BrandError, "Available: acme")`.
  - `test_default_used`: `write_default(home/".brand-motion/config.yaml","acme")`. Then
    `resolve(None).origin == "default"`.
  - `test_brands_but_no_default_errors`: two brands with no config raises a regex matching
    `"acme, beta"`.
  - `test_default_naming_deleted_brand_errors`.
  - `test_project_record_beats_default`: the project has `source.yaml` with `name: beta`, and the
    default is `acme`. Expect `name == "beta"` and `origin == "project"`.
  - `test_explicit_beats_project_record`.
  - `test_bundled_used_when_user_library_empty`: a brand in `.bundled` with a bundled
    `config.yaml` default gives `active_library()[2] == "bundled"`, and `resolve(None)` finds it.
  - `test_default_is_per_user_not_shared`: `write_default` writes under `.home`, never under
    `BRAND_MOTION_HOME`.
  - `test_valid_name`: `"acme"`, `"acme-2"` are valid. `"Acme"`, `"acme co"`, `"-x"`, `""` are
    not. `slugify("Acme Co") == "acme-co"`.
- [ ] **Step 2: Run** `python3 -m unittest tests.test_brandlib -v`. Expected: errors on
  `import brandlib`.
- [ ] **Step 3: Implement `scripts/brandlib.py`** with the interfaces above. Tests import it via
  `sys.path.insert(0, str(SKILL/"scripts"))` in `tests/helpers.py`.
- [ ] **Step 4: Run** `python3 -m unittest tests.test_brandlib -v`. Expected: all pass.
- [ ] **Step 5: Commit** `git add scripts/brandlib.py tests/ && git commit -m "Add brandlib: brand storage and resolution"`

### Task 2: `brandlib.check` (validation, contrast, fonts)

**Files:**
- Modify: `scripts/brandlib.py`
- Modify: `scripts/setup.py` (`check_fonts` delegates to `font_installed`)
- Create: `tests/test_check.py`

**Interfaces:**
- Consumes: `load_tokens`, `SKILL`, `make_brand` (Task 1)
- Produces:
  - `contrast(a: str, b: str) -> float`: WCAG 2.x ratio. Accepts `#rgb` / `#rrggbb`.
  - `parse_hex(value) -> str | None`: returns a normalized `#rrggbb`, or `None` if invalid.
  - `FONT_DIRS: list[Path]`: `~/Library/Fonts`, `/Library/Fonts`, `/System/Library/Fonts`
  - `font_installed(family: str) -> bool | None`: uses `fc-list : family` if
    `shutil.which("fc-list")`. Otherwise it scans `FONT_DIRS` for a font file whose stem, with
    spaces, `-` and `_` removed and lowercased, starts with the family normalized the same way.
    Returns `None` if neither source is available.
  - `check(md: Path) -> tuple[list[str], list[str]]`, which returns `(errors, warnings)`. It never
    raises; a `load_tokens` failure becomes an error.

Rules (exact, from the spec):
- Errors:
  - no tokens block, or a missing required key or theme key
  - an invalid hex color (message names `colors.<theme>.<key>`)
  - a font `file` or `logo` path (relative to `md.parent`) that doesn't exist
  - `fg`/`bg` < 4.5
- Warnings:
  - `muted`/`bg` < 3.0 or `accent`/`bg` < 3.0
  - a bundled font file with no `*OFL*`, `*LICENSE*` or `*license*` file in its folder
  - a display, label or mono family that isn't bundled and `font_installed` returns `False`
  - `logo` is null: `"no logo set; the wordmark '<wordmark or name>' will be used"`
  - both theme color dicts equal the skill's `BRANDING.md` colors, and `md` isn't the skill's own
    file: `"colors are still the Oriel example; fill in this brand's colors"`

- [ ] **Step 1: Write the failing tests:**
  - `test_contrast_known_values`: `contrast("#000","#fff")` ≈ 21.0 and
    `contrast("#777777","#ffffff")` ≈ 4.48 (`assertAlmostEqual(..., places=2)`).
  - `test_skill_brand_passes`: `check(SKILL/"BRANDING.md")` gives `errors == []`.
  - `test_low_fg_contrast_is_error`: a dark `fg` of `#20205a` on `bg` of `#16163f` → an error
    containing `"dark"` and `"fg"`.
  - `test_low_accent_is_warning_only`.
  - `test_check_hex_forms`: `#fff` is ok. `teal` and `rgb(1,2,3)` are errors naming the key.
  - `test_missing_font_file_is_error`, `test_missing_logo_file_is_error`.
  - `test_null_logo_warns`, `test_unfilled_skeleton_warns`.
  - `test_font_license_missing_warns`: delete the OFL file from the brand copy.
  - `test_font_installed_mac_fallback`: patch `shutil.which` to return `None` and `FONT_DIRS` to a
    temp folder containing `DMSans-Bold.ttf`. `font_installed("DM Sans") is True`, and
    `font_installed("Nope Sans") is False`. With an empty `FONT_DIRS` and no `fc-list`, it returns
    `None`.
- [ ] **Step 2: Run** `python3 -m unittest tests.test_check -v`. Expected: fail (`check` not
  defined).
- [ ] **Step 3: Implement** the functions above in `brandlib.py`. Change `setup.check_fonts(tk)`
  to warn only when `font_installed(fam) is False`. Keep its existing message text.
- [ ] **Step 4: Run the full suite.** Expected: all pass.
- [ ] **Step 5: Commit** `"Add brand check: tokens, contrast, assets, fonts"`

### Task 3: `setup.py` uses resolution and records the brand

**Files:**
- Modify: `scripts/setup.py` (`main`, `templates`, imports. Remove its own `load_tokens` and
  import it from `brandlib`.)
- Create: `tests/test_setup.py` (runs `setup.py` as a subprocess with the isolated env)

**Interfaces:**
- Consumes: `resolve`, `Resolved`, `BrandError`, `load_tokens` (Task 1)
- Produces:
  - `--brand` default becomes `None`, and its help text reads `"brand name or path to
    BRANDING.md"`.
  - Every run writes `<out>/brand/source.yaml`: `{name: <name>}` when `Resolved.name` is set,
    else `{path: <absolute md path>}`.
  - `templates()` keeps returning every template (so `--template brand-card` is accepted).
    `--list-templates` skips names in `HIDDEN_TEMPLATES = {"brand-card"}`.
  - The final print line becomes
    `brand: <name or path> (<display name>) from <origin description>`, where the origin
    description is one of:
    - `"--brand"`
    - `"this project's saved brand"`
    - `"default brand"`
    - `"built-in example; set up your own with brand.py new"`
  - `BrandError` → print to stderr, exit 2.

- [ ] **Step 1: Write the failing tests:**
  - `test_no_brands_unchanged`: `--out p --template showcase` produces `brand.css` byte-identical
    to the output of running today's `setup.py` with an explicit
    `--brand <skill>/BRANDING.md`. Stdout contains `"built-in example"`.
  - `test_uses_default_and_records_it`: `source.yaml` gives `{"name": "acme"}`.
  - `test_rerun_keeps_project_brand`: set up with `acme`, change the default to `beta`, and
    re-run without `--brand`. `brand.js` still has the Acme name.
  - `test_rerun_with_deleted_recorded_brand_errors`: exit code 2, and stderr contains `"acme"`
    and `"--brand"`.
  - `test_explicit_path_still_works`: `--brand <abs path to file>` records `path:`.
  - `test_brand_card_hidden_from_list` (needs Task 5's file; create an empty placeholder
    `templates/brand-card.html` with a `<!-- template: ... -->` comment in this task).
- [ ] **Step 2: Run** `python3 -m unittest tests.test_setup -v`. Expected: fail.
- [ ] **Step 3: Implement** the changes above.
- [ ] **Step 4: Run the full suite.** Expected: pass.
- [ ] **Step 5: Commit** `"setup.py: resolve brands by name and remember each project's brand"`

### Task 4: `brand.py` CLI (`list`, `new`, `use`, `path`, `check`)

**Files:**
- Create: `scripts/brand.py` (argparse subcommands. The module docstring shows usage the way
  `setup.py`'s does.)
- Create: `tests/test_brand_cli.py` (subprocess)

**Interfaces:**
- Consumes: everything from Tasks 1–2
- Produces: `copy_brand(src_md: Path, dest_dir: Path, rename: str | None) -> Path` in
  `brandlib.py`, also used by Task 6. It copies the md and every referenced asset:
  - font files go to `dest/fonts/<file name>`, together with any `*OFL*` / `*LICENSE*` /
    `*license*` files from the same source folder
  - the logo goes to `dest/<file name>`
  - each original path string inside the YAML block is replaced with the new relative path
  - with `rename`, it replaces the values of the `name:` and `wordmark:` lines in the YAML block
    and keeps their trailing comments

Exit codes: 0 ok, 1 check errors, 2 usage or `BrandError`.

| command | output / behavior |
|---|---|
| `list` | One line per brand: `* acme   Acme Corp` (`*` marks the default). Then `library: <dir> (user|bundled)`. With no brands: `No brands yet. Create one with: brand.py new <name>`. |
| `new <name> [--from PATH]` | Validates the name (on a bad name: `invalid name 'Acme Co'; try 'acme-co'`). Refuses if the brand exists. Creates the library folder if missing. Without `--from`: `copy_brand(SKILL/"BRANDING.md", ..., rename=name)`. With `--from` (file or folder): `copy_brand(src, ..., rename=None)`. If it's the first brand, writes the default. Prints the `BRANDING.md` path and `default: yes|no`. |
| `use <name>` | Name must exist. Writes the default. Prints `default brand: <name>`. |
| `path [name]` | Prints the absolute `BRANDING.md` path (default brand if omitted, else a `BrandError`). |
| `check [name]` | Prints `error: …` / `warning: …` lines, then `ok` or `N errors`. Exit 1 on errors. A name or a path is accepted (it goes through `resolve`). |

- [ ] **Step 1: Write the failing tests:**
  - `test_list_empty`
  - `test_new_creates_missing_library_root`: `BRAND_MOTION_HOME` doesn't exist yet. `new acme`
    gives exit 0, the folder exists, and `list` shows `* acme`.
  - `test_new_rejects_bad_name`: exit 2, stderr contains `acme-co`, and nothing is written.
  - `test_new_refuses_existing`
  - `test_new_skeleton_is_renamed_and_valid`: the YAML has `name: acme` and `wordmark: acme`,
    `fonts/DMSans-Variable.ttf` and `fonts/DMSans-OFL.txt` exist, `check acme` exits 0, and its
    output contains `"still the Oriel example"`.
  - `test_new_from_imports_assets`: from a temp brand with a logo at `../shared/logo.svg`, the logo
    is copied to the brand root and the path is rewritten to `logo.svg`.
  - `test_second_brand_not_default`, `test_use_sets_default`, `test_use_unknown_errors`
  - `test_path_prints_md`
  - `test_check_exit_codes`: a broken `fg` gives exit 1.
- [ ] **Step 2: Run the tests.** Expected: fail.
- [ ] **Step 3: Implement** `brand.py` and `copy_brand`.
- [ ] **Step 4: Run the full suite.** Expected: pass.
- [ ] **Step 5: Commit** `"Add brand.py: list, new, use, path, check"`

### Task 5: Brand card template and `brand.py show`

**Files:**
- Modify: `templates/brand-card.html` (replace the Task 3 placeholder)
- Modify: `scripts/brand.py` (add `show`)
- Create: `tests/test_show.py` (skip with `unittest.skipUnless` if `playwright` can't be imported
  or `ffmpeg` isn't on PATH)

**Prerequisite:** `pip install -r requirements.txt && python3 -m playwright install chromium`
(existing dependencies; playwright isn't installed on this machine yet).

**Interfaces:**
- Consumes: `check`, `resolve` (Tasks 1–2). Calls `scripts/setup.py` and `scripts/render.py` as
  subprocesses.
- Produces: `brand.py show [name] [--out PNG]`. The default output is `./brand-card-<name>.png`
  (`brand-card.png` for a path).

Template: two custom scenes (see the "custom scene" section of `references/scenes.md`), with
`theme: 'dark'` then `theme: 'light'`, fixed `dur: 1`, and no animation (everything is shown in
its final state). Each scene shows:
- the theme name as a label
- `Scenes.wordmark()` and the brand `name`
- seven swatches, each labeled with its token name and hex (read from `getComputedStyle`)
- one line each of display, body, label and mono text, each labeled with its family name
- a sample headline `Set up once. On brand every time.`
- a stat `73%` in `var(--accent)`

Use only brand classes and variables, with no gradients or shadows.

`show` steps:
1. Run `check`. Print the problems, and stop with exit 1 on errors.
2. Run `setup.py --brand <md> --template brand-card --out <tmp>`.
3. Run `render.py <tmp>/video.html --stills --still-dir <tmp>/stills`.
4. Stack the two JPGs vertically into one PNG with Pillow.
5. Print the PNG path.

- [ ] **Step 1: Write the failing test** `test_show_writes_card`. Make a brand, run `show acme
  --out <tmp>/card.png`, and expect exit 0, a file that exists, and a Pillow-opened size of
  `(1920, 2160)`. Also `test_show_stops_on_errors` (a broken `fg` gives exit 1 and no PNG; this
  one doesn't need playwright).
- [ ] **Step 2: Run the tests.** Expected: fail.
- [ ] **Step 3: Implement** the template and `show`.
- [ ] **Step 4: Run the tests, then look at the PNG yourself.** Open it with the Read tool and
  check for clipped or overlapping text and that both themes render.
- [ ] **Step 5: Commit** `"Add brand card preview: brand.py show"`

### Task 6: `brand.py package`

**Files:**
- Modify: `scripts/brand.py`
- Modify: `.gitignore` (add `brands/` and `brand-motion-skill.zip`)
- Create: `tests/test_package.py`

**Interfaces:**
- Consumes: `active_library`, `list_brands`, `read_default`, `check`, `copy_brand`
- Produces: `brand.py package [names...] [--out ZIP]`. The default output is
  `./brand-motion-skill.zip`.

Zip layout: a single top-level folder, `brand-motion/`, containing the skill. Exclude:
- `.git/`, `docs/`, `tests/`, `__pycache__/`
- `*.mp4`, `*_scenes/`, `stills/`, `my_video/`
- the skill's own `brands/` folder and any `*.zip`

Then add `brand-motion/brands/<name>/` for each selected brand (all brands if none are named),
copied with `copy_brand(..., rename=None)`, and `brand-motion/brands/config.yaml` with
`default:`. The default is the current default if it's included, else the first selected brand.
Every selected brand must pass `check`; on errors, print them and exit 1 without writing. When it
succeeds, print the zip path and:
`Upload it in Claude desktop: Settings → Capabilities → Skills (replace the existing brand-motion skill).`

- [ ] **Step 1: Write the failing tests:**
  - `test_package_contents`: two brands → the zip has `brand-motion/SKILL.md`,
    `brand-motion/brands/acme/BRANDING.md`, `brand-motion/brands/acme/fonts/DMSans-Variable.ttf`
    and `brand-motion/brands/config.yaml` with the default, and no `.git/`, `docs/` or `tests/`
    entries.
  - `test_package_selected_only`
  - `test_package_without_brands_errors`, `test_package_unknown_name_errors`
  - `test_package_refuses_failing_brand`
  - `test_packaged_skill_resolves_bundled`: unzip to a temp folder, then run the unzipped
    `scripts/setup.py` with an empty user library. It uses the bundled default, and stdout contains
    `"default brand"`.
- [ ] **Step 2: Run the tests.** Expected: fail.
- [ ] **Step 3: Implement** `package` with `zipfile`.
- [ ] **Step 4: Run the full suite.** Expected: pass.
- [ ] **Step 5: Commit** `"Add brand.py package for Claude desktop"`

### Task 7: Docs

**Files:**
- Modify: `SKILL.md`: add `brand.py` (and `brandlib.py`) to Files. Rewrite "1. Pick the brand",
  "Changing the brand of an existing video" and "Creating a brand" to follow the spec's "The agent
  flow" section exactly, covering:
  - picking a brand
  - first-time setup (steps 1–6, including the `## Sources` section and the found/guessed summary)
  - small updates
  - listing brands
  - Claude desktop

  Keep the existing rule against copying another company's identity. Add one gotcha: in a desktop
  sandbox where the skill folder is read-only, copy the bundled brand into the user library with
  `brand.py new <name> --from <path>` before editing, then `package`.
- Modify: `README.md`:
  - "Make it your brand": `brand.py new` → edit → `show` → `use`, plus `BRAND_MOTION_HOME` for
    shared folders.
  - "Use with Claude": add the desktop path (set up, `brand.py package`, upload the zip).
  - "Project layout": add `tests/`.
- Modify: `BRANDING.md` header paragraph: replace "To rebrand, edit the tokens…" with a pointer to
  `python3 scripts/brand.py new <name>`. This file is the example and skeleton.

- [ ] **Step 1: Make the edits.**
- [ ] **Step 2: Verify.** Run every command shown in `SKILL.md` and the README against a temp
  `HOME` and `BRAND_MOTION_HOME`, copying each one verbatim from the docs. All must succeed. Then
  run `grep -n "replace the skill's copy" SKILL.md README.md`, which must find nothing.
- [ ] **Step 3: Run the full suite** (`python3 -m unittest discover -s tests -v`). Expected: all
  pass.
- [ ] **Step 4: Commit** `"Document the brand library workflow"`
