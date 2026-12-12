"""Brand storage and resolution for brand-motion.

A brand is a folder containing BRANDING.md. Brands live in the user library
($BRAND_MOTION_HOME/brands, else ~/.brand-motion/brands) or the bundled library
(<skill>/brands). The user's default brand is always ~/.brand-motion/config.yaml.
"""
from __future__ import annotations

import os, re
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


def read_default(config_file: Path) -> str | None:
    if not config_file.is_file():
        return None
    data = yaml.safe_load(config_file.read_text(encoding="utf-8")) or {}
    value = data.get("default") if isinstance(data, dict) else None
    return str(value) if value else None


def write_default(config_file: Path, name: str) -> None:
    config_file.parent.mkdir(parents=True, exist_ok=True)
    config_file.write_text(yaml.safe_dump({"default": name}), encoding="utf-8")


def load_tokens(md: Path) -> dict:
    text = md.read_text(encoding="utf-8")
    m = re.search(r"```ya?ml\s*\n(.*?)```", text, re.S)
    if not m:
        raise BrandError(f"No ```yaml tokens block found in {md}")
    tokens = yaml.safe_load(m.group(1)) or {}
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
            f"'{value}' is neither an existing BRANDING.md path nor a known brand. "
            + _available(brands_dir)
        )
    if project is not None:
        rec = Path(project) / "brand" / "source.yaml"
        if rec.is_file():
            data = yaml.safe_load(rec.read_text(encoding="utf-8")) or {}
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
