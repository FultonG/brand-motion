"""Shared test helpers. Importing this module puts scripts/ on sys.path."""
from __future__ import annotations
import contextlib, os, re, shutil, sys, tempfile
from pathlib import Path
from types import SimpleNamespace

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "scripts"))

import brandlib  # noqa: E402


@contextlib.contextmanager
def isolated_env():
    """Point HOME, BRAND_MOTION_HOME and the bundled library at temp dirs."""
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        env = SimpleNamespace(home=t / "home", lib=t / "lib", bundled=t / "bundled")
        for p in (env.home, env.lib, env.bundled):
            p.mkdir()
        saved = {k: os.environ.get(k) for k in ("HOME", "BRAND_MOTION_HOME", "BRAND_MOTION_BUNDLED_DIR")}
        os.environ.update(HOME=str(env.home), BRAND_MOTION_HOME=str(env.lib),
                          BRAND_MOTION_BUNDLED_DIR=str(env.bundled))
        try:
            yield env
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


def make_brand(brands_dir: Path, name: str, **color_overrides) -> Path:
    """Copy the skill's BRANDING.md and fonts into brands_dir/name/. Overrides replace
    colour values in both themes, e.g. accent="#123456". Returns the new BRANDING.md."""
    d = Path(brands_dir) / name
    d.mkdir(parents=True, exist_ok=True)
    text = (SKILL / "BRANDING.md").read_text(encoding="utf-8")
    for key, val in color_overrides.items():
        text, n = re.subn(rf'^(\s+{re.escape(key)}:\s*)"[^"]*"', lambda m: f'{m.group(1)}"{val}"', text, flags=re.M)
        if not n:
            raise ValueError(f"color override {key}={val!r} matched nothing in BRANDING.md")
    md = d / "BRANDING.md"
    md.write_text(text, encoding="utf-8")
    shutil.copytree(SKILL / "brand-assets", d / "brand-assets", dirs_exist_ok=True)
    return md
