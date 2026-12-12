#!/usr/bin/env python3
"""Manage the brand library for brand-motion.

    python3 brand.py list                         brands in the active library; * marks the default
    python3 brand.py new <name> [--from PATH]     create a brand (skeleton, or import a BRANDING.md/folder)
    python3 brand.py use <name>                   make a brand the default
    python3 brand.py path [name]                  print a brand's BRANDING.md path (default if no name)
    python3 brand.py check [name|path]            validate tokens, contrast, assets, fonts
    python3 brand.py show [name|path] [--out PNG] render a brand card (both themes) to a PNG
    python3 brand.py package [names...] [--out ZIP] zip the skill with brands baked in (Claude desktop)

Exit codes: 0 ok, 1 check errors, 2 usage or brand problem. Never prompts.
"""
import argparse, subprocess, sys, tempfile, zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brandlib  # noqa: E402
from brandlib import BrandError, SKILL  # noqa: E402


def current_default(brands_dir, config_file):
    d = brandlib.read_default(config_file)
    return d if d in brandlib.list_brands(brands_dir) else None


def cmd_list(a):
    brands_dir, config, kind = brandlib.active_library()
    names = brandlib.list_brands(brands_dir)
    if not names:
        print("No brands yet. Create one with: brand.py new <name>")
        return 0
    default = current_default(brands_dir, config)
    for n in names:
        label = brandlib.load_tokens(brands_dir / n / "BRANDING.md").get("name", "") if _loadable(brands_dir / n) else ""
        print(f"{'*' if n == default else ' '} {n:<12} {label}".rstrip())
    print(f"library: {brands_dir} ({kind})")
    return 0


def _loadable(d):
    try:
        brandlib.load_tokens(d / "BRANDING.md")
        return True
    except (BrandError, OSError):
        return False


def cmd_new(a):
    name = a.name
    if not brandlib.valid_name(name):
        slug = brandlib.slugify(name)
        raise BrandError(f"invalid name '{name}'" + (f"; try '{slug}'" if slug else "; use lowercase letters, digits and hyphens"))
    root = brandlib.library_dir()
    dest = root / name
    if dest.exists():
        raise BrandError(f"brand '{name}' already exists at {dest}")
    if a.src:
        src = Path(a.src).expanduser()
        src_md = src / "BRANDING.md" if src.is_dir() else src
        if not src_md.is_file():
            raise BrandError(f"no BRANDING.md at {a.src}")
        md = brandlib.copy_brand(src_md, dest, None)
    else:
        md = brandlib.copy_brand(SKILL / "BRANDING.md", dest, name)
    config = brandlib.user_root() / "config.yaml"
    first = brandlib.list_brands(root) == [name]
    if first:
        brandlib.write_default(config, name)
    print(f"created {md}")
    print(f"default: {'yes' if first else 'no'}")
    return 0


def cmd_use(a):
    brands_dir, config, _ = brandlib.active_library()
    if a.name not in brandlib.list_brands(brands_dir):
        raise BrandError(f"unknown brand '{a.name}'. " + brandlib._available(brands_dir))
    brandlib.write_default(config, a.name)
    print(f"default brand: {a.name}")
    return 0


def cmd_path(a):
    print(brandlib.resolve(a.name).md.resolve())
    return 0


def cmd_check(a):
    r = brandlib.resolve(a.name)
    errors, warnings = brandlib.check(r.md)
    for e in errors:
        print(f"error: {e}")
    for w in warnings:
        print(f"warning: {w}")
    print(f"{len(errors)} error{'s' if len(errors) != 1 else ''}" if errors else "ok")
    return 1 if errors else 0


def cmd_show(a):
    from PIL import Image
    r = brandlib.resolve(a.name)
    if cmd_check(argparse.Namespace(name=a.name)) == 1:
        return 1
    out = Path(a.out) if a.out else Path.cwd() / (f"brand-card-{r.name}.png" if r.name else "brand-card.png")
    scripts = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for cmd in ([scripts / "setup.py", "--brand", str(r.md), "--template", "brand-card", "--out", str(tmp)],
                    [scripts / "render.py", str(tmp / "video.html"), "--stills", "--still-dir", str(tmp / "stills")]):
            p = subprocess.run([sys.executable, *map(str, cmd)], capture_output=True, text=True)
            if p.returncode:
                raise BrandError(f"{cmd[0].name} failed:\n{(p.stderr or p.stdout).strip()}")
        shots = sorted((tmp / "stills").glob("*.jpg"))
        if len(shots) != 2:
            raise BrandError(f"expected 2 card images, got {len(shots)}")
        ims = [Image.open(s).convert("RGB") for s in shots]
        card = Image.new("RGB", (ims[0].width, sum(i.height for i in ims)))
        y = 0
        for im in ims:
            card.paste(im, (0, y)); y += im.height
        out.parent.mkdir(parents=True, exist_ok=True)
        card.save(out)
    print(out.resolve())
    return 0


_SKIP_DIRS = {".git", "docs", "tests", "__pycache__", "stills", "my_video", ".superpowers"}


def _skip(rel: Path) -> bool:
    if rel.parts[0] == "brands":  # the skill's own brands/ is replaced by the selection
        return True
    if any(p in _SKIP_DIRS or p.endswith("_scenes") for p in rel.parts[:-1] + (rel.parts[-1],)):
        return True
    return rel.suffix in (".mp4", ".zip") or rel.name == ".DS_Store"


def cmd_package(a):
    brands_dir, config, _ = brandlib.active_library()
    available = brandlib.list_brands(brands_dir)
    if not available:
        raise BrandError("no brands to package. Create one with: brand.py new <name>")
    names = list(dict.fromkeys(a.names)) or available
    for n in names:
        if n not in available:
            raise BrandError(f"unknown brand '{n}'. " + brandlib._available(brands_dir))
    failed = False
    for n in names:
        errors, _ = brandlib.check(brands_dir / n / "BRANDING.md")
        for e in errors:
            print(f"error: {n}: {e}")
        failed = failed or bool(errors)
    if failed:
        return 1
    default = current_default(brands_dir, config)
    if default not in names:
        default = names[0]
    out = Path(a.out) if a.out else Path.cwd() / "brand-motion-skill.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / "brands"
        for n in names:
            brandlib.copy_brand(brands_dir / n / "BRANDING.md", stage / n, None)
        brandlib.write_default(stage / "config.yaml", default)
        tmp_zip = Path(tmp) / "out.zip"
        with zipfile.ZipFile(tmp_zip, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(SKILL.rglob("*")):
                rel = f.relative_to(SKILL)
                if f.is_file() and not _skip(rel):
                    z.write(f, Path("brand-motion", rel).as_posix())
            for f in sorted(stage.rglob("*")):
                if f.is_file():
                    z.write(f, Path("brand-motion", "brands", f.relative_to(stage)).as_posix())
        out.write_bytes(tmp_zip.read_bytes())
    print(out.resolve())
    print("Upload it in Claude desktop: Settings \u2192 Capabilities \u2192 Skills (replace the existing brand-motion skill).")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Manage the brand-motion brand library.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="list brands").set_defaults(fn=cmd_list)
    p = sub.add_parser("new", help="create a brand"); p.set_defaults(fn=cmd_new)
    p.add_argument("name"); p.add_argument("--from", dest="src", metavar="PATH", help="BRANDING.md or brand folder to import")
    p = sub.add_parser("use", help="set the default brand"); p.set_defaults(fn=cmd_use)
    p.add_argument("name")
    p = sub.add_parser("path", help="print a brand's BRANDING.md path"); p.set_defaults(fn=cmd_path)
    p.add_argument("name", nargs="?")
    p = sub.add_parser("check", help="validate a brand"); p.set_defaults(fn=cmd_check)
    p.add_argument("name", nargs="?", help="brand name or path to BRANDING.md/folder")
    p = sub.add_parser("show", help="render a brand card PNG"); p.set_defaults(fn=cmd_show)
    p.add_argument("name", nargs="?", help="brand name or path to BRANDING.md/folder")
    p.add_argument("--out", help="output PNG (default ./brand-card-<name>.png)")
    p = sub.add_parser("package", help="zip the skill with brands baked in"); p.set_defaults(fn=cmd_package)
    p.add_argument("names", nargs="*", help="brands to include (default: all)")
    p.add_argument("--out", help="output zip (default ./brand-motion-skill.zip)")
    a = ap.parse_args(argv)
    try:
        return a.fn(a)
    except BrandError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
