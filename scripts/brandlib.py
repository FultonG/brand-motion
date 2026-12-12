"""Brand storage and resolution for brand-motion.

A brand is a folder containing BRANDING.md. Brands live in the user library
($BRAND_MOTION_HOME/brands, else ~/.brand-motion/brands) or the bundled library
(<skill>/brands). The user's default brand is always ~/.brand-motion/config.yaml.
"""
from __future__ import annotations

import json, os, re, shutil, subprocess
from dataclasses import dataclass
from pathlib import Path

import yaml

SKILL = Path(__file__).resolve().parent.parent
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


class BrandError(Exception):
    """A user-facing problem; the message is shown as-is."""


def user_root() -> Path:
    return Path.home() / ".brand-motion"


def library_dir() -> Path:
    env = os.environ.get("BRAND_MOTION_HOME")
    return (Path(env) if env else user_root()) / "brands"


def bundled_dir() -> Path:
    # BRAND_MOTION_BUNDLED_DIR is a test-only override, not user-facing.
    env = os.environ.get("BRAND_MOTION_BUNDLED_DIR")
    return Path(env) if env else SKILL / "brands"


def list_brands(brands_dir: Path) -> list[str]:
    if not brands_dir.is_dir():
        return []
    return sorted(p.name for p in brands_dir.iterdir() if (p / "BRANDING.md").is_file())


def active_library() -> tuple[Path, Path, str]:
    """(brands_dir, config_file, kind): user library if it has brands, else bundled if it has."""
    user = library_dir()
    if list_brands(user):
        return user, user_root() / "config.yaml", "user"
    bundled = bundled_dir()
    if list_brands(bundled):
        return bundled, bundled / "config.yaml", "bundled"
    return user, user_root() / "config.yaml", "user"


def valid_name(name: str) -> bool:
    return bool(NAME_RE.match(name))


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _load_yaml(text: str, where) -> dict:
    """Parse YAML that must be a mapping; any problem is a BrandError naming `where`."""
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise BrandError(f"{where} is not valid YAML: {str(e).splitlines()[0]}") from None
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise BrandError(f"{where} must be a YAML mapping (key: value), not a {type(data).__name__}")
    return data


def read_default(config_file: Path) -> str | None:
    if not config_file.is_file():
        return None
    data = _load_yaml(config_file.read_text(encoding="utf-8"), config_file)
    value = data.get("default")
    return str(value) if value else None


def write_default(config_file: Path, name: str) -> None:
    config_file.parent.mkdir(parents=True, exist_ok=True)
    config_file.write_text(yaml.safe_dump({"default": name}), encoding="utf-8")


def load_tokens(md: Path) -> dict:
    try:
        text = md.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise BrandError(f"{md} is not valid UTF-8 text") from None
    m = re.search(r"```ya?ml\s*\n(.*?)```", text, re.S)
    if not m:
        raise BrandError(f"No ```yaml tokens block found in {md}")
    tokens = _load_yaml(m.group(1), f"the tokens block in {md}")
    for key in ("colors", "type", "motion", "format"):
        if key not in tokens:
            raise BrandError(f"BRANDING tokens are missing '{key}'")
    return tokens


@dataclass
class Resolved:
    md: Path
    name: str | None
    origin: str  # "path" | "name" | "project" | "default" | "fallback"


def _available(brands_dir: Path) -> str:
    names = list_brands(brands_dir)
    return f"Available: {', '.join(names)}" if names else "No brands set up yet"


def _lookup(value: str, origin: str | None) -> Resolved | None:
    """Resolve a path or a brand name; None if it is neither. origin=None means
    "path" or "name" according to which matched."""
    p = Path(value).expanduser()
    if p.is_file():
        return Resolved(p, None, origin or "path")
    if p.is_dir() and (p / "BRANDING.md").is_file():
        return Resolved(p / "BRANDING.md", None, origin or "path")
    if valid_name(value):
        brands_dir = active_library()[0]
        if value in list_brands(brands_dir):
            return Resolved(brands_dir / value / "BRANDING.md", value, origin or "name")
    return None


def resolve(value: str | None, project: Path | None = None) -> Resolved:
    brands_dir, config_file, _ = active_library()
    if value:
        r = _lookup(value, None)
        if r:
            return r
        raise BrandError(
            f"unknown brand '{value}' (and not an existing BRANDING.md path). "
            + _available(brands_dir)
        )
    if project is not None:
        rec = Path(project) / "brand" / "source.yaml"
        if rec.is_file():
            data = _load_yaml(rec.read_text(encoding="utf-8"), rec)
            if data.get("fallback"):  # built with the bundled example; it stays that way
                return Resolved(SKILL / "BRANDING.md", None, "project")
            recorded = data.get("name") or data.get("path")
            r = _lookup(str(recorded), "project") if recorded else None
            if not r:
                raise BrandError(
                    f"this project was built with brand '{recorded}', which is missing. "
                    f"{_available(brands_dir)}. pass --brand <name|path> to choose one"
                )
            return r
    names = list_brands(brands_dir)
    if not names:
        return Resolved(SKILL / "BRANDING.md", None, "fallback")
    default = read_default(config_file)
    if default and default in names:
        return Resolved(brands_dir / default / "BRANDING.md", default, "default")
    raise BrandError(
        (f"default brand '{default}' not found. " if default else "no default brand set. ")
        + f"{_available(brands_dir)}. pass --brand or run brand.py use <name>"
    )


def adopt_bundled() -> list[str]:
    """Copy every bundled brand (and the bundled default) into the user library.
    No-op, returning [], if the user library already has brands or there are no bundled ones.
    Returns the names copied."""
    if list_brands(library_dir()):
        return []
    bundled = bundled_dir()
    names = list_brands(bundled)
    if not names:
        return []
    for n in names:
        copy_brand(bundled / n / "BRANDING.md", library_dir() / n, None)
    default = read_default(bundled / "config.yaml")
    if default in names:
        write_default(user_root() / "config.yaml", default)
    return names


# ---- copy ----

_LICENSE_GLOBS = ("*OFL*", "*LICENSE*", "*license*")


def copy_brand(src_md: Path, dest_dir: Path, rename: str | None = None) -> Path:
    """Copy a BRANDING.md and the fonts/logo it references into dest_dir; return the new md.
    Fonts (plus licence files beside them) go to fonts/, the logo to the brand root, and
    the paths in the tokens block are rewritten. rename replaces `name:` and `wordmark:`."""
    src_md, dest_dir = Path(src_md), Path(dest_dir)
    tk = load_tokens(src_md)
    if not isinstance(tk["type"], dict):
        raise BrandError(f"'type' in {src_md} must be a mapping (display, label, mono, fonts)")
    if tk["type"].get("fonts") is not None and not isinstance(tk["type"]["fonts"], list):
        raise BrandError(f"'type.fonts' in {src_md} must be a list of {{family, file}} entries")
    text = src_md.read_text(encoding="utf-8")
    m = re.search(r"```ya?ml\s*\n(.*?)```", text, re.S)
    block, start = m.group(1), m.start(1)
    sub = {}  # original path string -> new relative path
    todo = []  # (source file, destination file)
    for f in tk["type"].get("fonts") or []:
        if isinstance(f, dict) and isinstance(f.get("file"), str):
            src = src_md.parent / f["file"]
            if src.is_file():
                sub[f["file"]] = f"fonts/{src.name}"
                todo.append((src, dest_dir / "fonts" / src.name))
                for pat in _LICENSE_GLOBS:
                    todo += [(l, dest_dir / "fonts" / l.name) for l in src.parent.glob(pat)
                             if l.is_file() and (l, dest_dir / "fonts" / l.name) not in todo]
    logo = tk.get("logo")
    if isinstance(logo, str) and (src_md.parent / logo).is_file():
        sub[logo] = (src_md.parent / logo).name
        todo.append((src_md.parent / logo, dest_dir / sub[logo]))
    for old, new in sub.items():
        block = re.sub(r"(?<![\w./-])" + re.escape(old) + r"(?![\w./-])", new, block)
    if rename:
        value = rename
        try:
            plain = isinstance(yaml.safe_load(f"k: {rename}")["k"], str)
        except (yaml.YAMLError, TypeError, KeyError):
            plain = False
        if not plain:
            value = json.dumps(rename)  # a JSON string is valid YAML double-quoted
        for key in ("name", "wordmark"):
            block = re.sub(rf"^({key}:[ \t]*)(?:\"[^\"]*\"|'[^']*'|[^#\n]*?)([ \t]*(?:#.*)?)$",
                           lambda mm: mm.group(1) + value + mm.group(2), block, count=1, flags=re.M)
    dest_dir.mkdir(parents=True, exist_ok=True)
    for src, dst in todo:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    out = dest_dir / "BRANDING.md"
    out.write_text(text[:start] + block + text[start + len(m.group(1)):], encoding="utf-8")
    return out


# ---- check ----

THEME_KEYS = ("bg", "fg", "muted", "line", "panel", "accent", "neutral")
FONT_DIRS = [Path.home() / "Library" / "Fonts", Path("/Library/Fonts"), Path("/System/Library/Fonts")]
FONT_EXTS = {".ttf", ".otf", ".ttc", ".otc", ".woff", ".woff2"}
_HEX_RE = re.compile(r"^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def parse_hex(value) -> str | None:
    """Normalise #rgb / #rrggbb to lowercase #rrggbb; None if invalid."""
    if not isinstance(value, str) or not _HEX_RE.match(value):
        return None
    h = value[1:].lower()
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return "#" + h


def _luminance(hex6: str) -> float:
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(int(hex6[i:i + 2], 16)) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    """WCAG 2.x contrast ratio between two hex colors."""
    pa, pb = parse_hex(a), parse_hex(b)
    if not pa or not pb:
        raise ValueError(f"invalid hex color: {a if not pa else b}")
    hi, lo = sorted((_luminance(pa), _luminance(pb)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _norm_font(s: str) -> str:
    return re.sub(r"[\s_-]", "", s).lower()


def font_installed(family: str) -> bool | None:
    """True/False if we can tell whether the family is installed, None if we can't."""
    if shutil.which("fc-list"):
        try:
            out = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True, timeout=10).stdout
            return family.lower() in out.lower()
        except subprocess.TimeoutExpired:
            return None
        except OSError:
            pass
    dirs = [d for d in FONT_DIRS if d.is_dir()]
    if not dirs:
        return None
    want = _norm_font(family)
    return any(
        f.suffix.lower() in FONT_EXTS and _norm_font(f.stem).startswith(want)
        for d in dirs for f in d.rglob("*")
    )


def check(md: Path) -> tuple[list[str], list[str]]:
    """Validate a BRANDING.md. Returns (errors, warnings); never raises."""
    errors: list[str] = []
    warnings: list[str] = []
    md = Path(md)
    try:
        tk = load_tokens(md)
    except (BrandError, OSError, UnicodeDecodeError) as e:
        return [str(e)], warnings
    colors = tk["colors"] if isinstance(tk["colors"], dict) else {}
    themes = {}
    for theme in ("dark", "light"):
        t = colors.get(theme)
        if not isinstance(t, dict):
            errors.append(f"colors.{theme} is missing")
            continue
        themes[theme] = t
        for key in THEME_KEYS:
            if key not in t:
                errors.append(f"colors.{theme}.{key} is missing")
            elif parse_hex(t[key]) is None:
                errors.append(f"colors.{theme}.{key} is not a valid hex color: {t[key]!r}")
    for theme, t in themes.items():
        ok = lambda k: parse_hex(t.get(k)) is not None
        if ok("fg") and ok("bg") and (r := contrast(t["fg"], t["bg"])) < 4.5:
            errors.append(f"{theme} fg/bg contrast is {r:.2f}, below 4.5")
        for k in ("muted", "accent"):
            if ok(k) and ok("bg") and (r := contrast(t[k], t["bg"])) < 3.0:
                warnings.append(f"{theme} {k}/bg contrast is {r:.2f}, below 3.0")

    ty = tk["type"] if isinstance(tk["type"], dict) else {}
    if not isinstance(tk["type"], dict):
        errors.append(f"type must be a mapping (display, label, mono, fonts), not {tk['type']!r}")
    fonts = ty.get("fonts") or []
    if not isinstance(fonts, list):
        errors.append(f"type.fonts must be a list of {{family, file}} entries, not {fonts!r}")
        fonts = []
    bundled = set()
    for f in fonts:
        if not isinstance(f, dict) or not f.get("file") or not isinstance(f["file"], str):
            errors.append("type.fonts entry has no valid 'file' (expected a path string)")
            continue
        if isinstance(f.get("family"), str):
            bundled.add(f["family"])
        path = md.parent / f["file"]
        if not path.is_file():
            errors.append(f"font file not found: {f['file']}")
        elif not any(any(path.parent.glob(pat)) for pat in ("*OFL*", "*LICENSE*", "*license*")):
            warnings.append(f"no license file (OFL/LICENSE) next to bundled font {path.name}")
    for k in ("display", "label", "mono"):
        fam = (ty.get(k) or {}).get("family") if isinstance(ty.get(k), dict) else None
        if fam and not isinstance(fam, str):
            errors.append(f"type.{k}.family must be a string, not {fam!r}")
        elif fam and fam not in bundled and font_installed(fam) is False:
            warnings.append(f"font '{fam}' is not installed or bundled; text will fall back to a default face")

    logo = tk.get("logo")
    if not logo:
        warnings.append(f"no logo set; the wordmark '{tk.get('wordmark') or tk.get('name')}' will be used")
    elif not isinstance(logo, str):
        errors.append(f"logo must be a file path string, not {logo!r}")
    elif not (md.parent / logo).is_file():
        errors.append(f"logo file not found: {logo}")

    if md.resolve() != (SKILL / "BRANDING.md").resolve():
        try:
            oriel = load_tokens(SKILL / "BRANDING.md")["colors"]
            if themes and all(colors.get(k) == oriel.get(k) for k in ("dark", "light")):
                warnings.append("colors are still the Oriel example; fill in this brand's colors")
        except (BrandError, OSError, UnicodeDecodeError):
            pass
    return errors, warnings
