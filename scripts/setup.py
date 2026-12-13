#!/usr/bin/env python3
"""Create (or refresh) a brand-motion video project.

    python3 setup.py --out my_video [--brand path/to/BRANDING.md] [--template agent-demo]
    python3 setup.py --list-templates

Writes into the project folder:
  runtime/            engine, scene library, base CSS (always refreshed)
  brand/brand.css     CSS variables generated from the BRANDING.md tokens (always refreshed)
  brand/brand.js      window.BRAND = tokens (always refreshed)
  brand/assets/...    fonts and logo referenced by the tokens (copied)
  video.html          storyboard from the chosen template (only if missing, or with --force-template)

Re-run after editing BRANDING.md to restyle an existing video without touching video.html.
"""
import argparse, json, re, shutil, sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brandlib  # noqa: E402
from brandlib import BrandError, load_tokens, resolve  # noqa: E402

SKILL = Path(__file__).resolve().parent.parent
TEMPLATES = SKILL / "templates"
HIDDEN_TEMPLATES = {"brand-card"}
ORIGINS = {
    "path": "--brand", "name": "--brand",
    "project": "this project's saved brand",
    "default": "default brand",
    "fallback": "built-in example; set up your own with brand.py new",
}


def stack(name, generic):
    return f"'{name}', {generic}"


def build_css(tk: dict) -> str:
    f, ty, lay = tk["format"], tk["type"], tk.get("layout", {})
    d = ty["display"]
    lb = ty.get("label") or ty.get("mono")
    mo = ty.get("mono") or {"family": "monospace"}
    body = ty.get("body") or {}
    sz = ty.get("sizes", {})
    out = []
    for fnt in ty.get("fonts") or []:
        out.append(
            "@font-face { font-family: '%s'; src: url('%s'); font-weight: %s; font-style: %s; }"
            % (fnt["family"], "assets/" + Path(fnt["file"]).name, fnt.get("weight", 400), fnt.get("style", "normal"))
        )
    radius = lay.get("radius", 2)
    root = {
        "--w": f"{f['width']}px",
        "--h": f"{f['height']}px",
        "--margin": f"{lay.get('margin', 96)}px",
        "--radius": f"{radius}px",
        "--radius-sm": f"{lay.get('radius_small', max(0, round(radius / 3)))}px",
        "--font-display": stack(d["family"], "system-ui, sans-serif"),
        "--weight-display": d.get("weight", 400),
        "--track-display": d.get("tracking", "normal"),
        "--font-body": stack(body.get("family") or d["family"], "system-ui, sans-serif"),
        "--weight-body": body.get("weight", 400),
        "--font-label": stack(lb["family"], "system-ui, sans-serif"),
        "--weight-label": lb.get("weight", 400),
        "--track-label": lb.get("tracking", "0.06em"),
        "--label-case": "uppercase" if lb.get("uppercase", True) else "none",
        "--font-mono": stack(mo["family"], "ui-monospace, monospace"),
    }
    defaults = {"hero": 220, "h1": 128, "h2": 60, "body": 34, "label": 17}
    for k, v in defaults.items():
        root[f"--s-{k}"] = f"{sz.get(k, v)}px"
    out.append(":root {\n" + "\n".join(f"  {k}: {v};" for k, v in root.items()) + "\n}")
    for theme in ("dark", "light"):
        c = tk["colors"][theme]
        out.append(f"[data-theme={theme}] {{\n" + "\n".join(f"  --{k}: {v};" for k, v in c.items()) + "\n}")
    return "\n\n".join(out) + "\n"


def check_fonts(tk):
    """Warn when a font family is neither bundled nor installed (it would silently fall back)."""
    bundled = {f["family"] for f in tk["type"].get("fonts") or []}
    fams = {tk["type"][k]["family"] for k in ("display", "label", "mono") if tk["type"].get(k)}
    for fam in sorted(fams - bundled):
        if brandlib.font_installed(fam) is False:
            print(f"warning: font '{fam}' is not installed or bundled; text will fall back to a default face", file=sys.stderr)


def templates():
    return sorted(p.stem for p in TEMPLATES.glob("*.html"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brand", default=None, help="brand name or path to BRANDING.md")
    ap.add_argument("--out")
    ap.add_argument("--template", default="showcase", help="storyboard to start from (see --list-templates)")
    ap.add_argument("--force-template", action="store_true")
    ap.add_argument("--list-templates", action="store_true")
    a = ap.parse_args()

    if a.list_templates:
        for t in templates():
            if t in HIDDEN_TEMPLATES:
                continue
            first = (TEMPLATES / f"{t}.html").read_text(encoding="utf-8")
            m = re.search(r"<!--\s*template:\s*(.*?)-->", first, re.S)
            print(f"{t:18} {m.group(1).strip() if m else ''}")
        return
    if not a.out:
        ap.error("--out is required")
    if a.template not in templates():
        shown = [t for t in templates() if t not in HIDDEN_TEMPLATES]
        sys.exit(f"unknown template '{a.template}'. Available: {', '.join(shown)}")

    out = Path(a.out).resolve()
    try:
        res = resolve(a.brand, out)
        brand_md = res.md.resolve()
        tk = load_tokens(brand_md)
    except BrandError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(2)
    check_fonts(tk)

    (out / "brand" / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copytree(SKILL / "runtime", out / "runtime", dirs_exist_ok=True)

    def copy_asset(rel):
        src = (brand_md.parent / rel).resolve()
        if not src.exists():
            print(f"warning: asset not found: {src}", file=sys.stderr)
            return None
        shutil.copy2(src, out / "brand" / "assets" / src.name)
        return "brand/assets/" + src.name

    for fnt in tk["type"].get("fonts") or []:
        copy_asset(fnt["file"])
    js_tokens = dict(tk)
    if tk.get("logo"):
        js_tokens["logo"] = copy_asset(tk["logo"])

    (out / "brand" / "brand.css").write_text(build_css(tk), encoding="utf-8")
    (out / "brand" / "brand.js").write_text("window.BRAND = " + json.dumps(js_tokens, indent=2) + ";\n", encoding="utf-8")

    if res.name:
        source = {"name": res.name}
    elif res.origin == "fallback" or (res.origin == "project" and brand_md == (SKILL / "BRANDING.md").resolve()):
        source = {"fallback": True}  # not the skill's absolute path: the skill folder may move
    else:
        source = {"path": str(brand_md)}
    (out / "brand" / "source.yaml").write_text(yaml.safe_dump(source), encoding="utf-8")

    vid = out / "video.html"
    if a.force_template or not vid.exists():
        shutil.copy2(TEMPLATES / f"{a.template}.html", vid)
    print(f"project ready: {out}\n  storyboard: {vid}\n  brand: {res.name or brand_md} ({tk.get('name', 'unnamed')}) from {ORIGINS[res.origin]}")


if __name__ == "__main__":
    main()
