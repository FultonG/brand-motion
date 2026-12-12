#!/usr/bin/env python3
"""Pull a starting palette from reference frames, screenshots or a logo, to seed BRANDING.md.

    python3 palette.py frame1.jpg [frame2.png ...] [--colors 8]
    python3 palette.py reference.mp4 --frames 12        # samples frames from a video

Prints the dominant colors (hex, share of pixels, lightness) so you can assign them to
bg / fg / muted / line / panel / accent / neutral for the dark and light themes.
"""
import argparse, subprocess, sys, tempfile, warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)
from pathlib import Path

from PIL import Image


def frames_from_video(path, n):
    d = Path(tempfile.mkdtemp())
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).strip())
    out = []
    for i in range(n):
        t = dur * (i + 0.5) / n
        f = d / f"f{i:02d}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", path, "-frames:v", "1", "-vf", "scale=480:-1", str(f)], check=True)
        out.append(f)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--colors", type=int, default=10)
    ap.add_argument("--frames", type=int, default=10)
    a = ap.parse_args()

    imgs = []
    for p in a.inputs:
        if Path(p).suffix.lower() in (".mp4", ".mov", ".webm", ".mkv", ".m4v"):
            imgs += frames_from_video(p, a.frames)
        else:
            imgs.append(Path(p))
    w = 320
    tiles = [Image.open(p).convert("RGB").resize((w, int(w * Image.open(p).height / Image.open(p).width))) for p in imgs]
    H = sum(t.height for t in tiles)
    sheet = Image.new("RGB", (w, H))
    y = 0
    for t in tiles:
        sheet.paste(t, (0, y)); y += t.height
    q = sheet.quantize(colors=a.colors, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[: a.colors * 3]
    counts = sorted(q.getcolors(), reverse=True)
    total = sum(c for c, _ in counts)
    print("Dominant colors (backgrounds, text, neutrals):")
    print(f"  {'hex':8}  {'share':>6}  {'L':>4}")
    for c, idx in counts:
        r, g, b = pal[idx * 3: idx * 3 + 3]
        L = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255
        print(f"  #{r:02x}{g:02x}{b:02x}  {100 * c / total:5.1f}%  {L:.2f}")

    # accent candidates: saturated pixels only, which median cut over the whole frame drowns out
    hsv = sheet.convert("HSV")
    sat = [px for px, hv in zip(sheet.getdata(), hsv.getdata()) if hv[1] > 70 and hv[2] > 50]
    if len(sat) < 50:
        print("\nNo clear accent colors (fewer than 50 saturated pixels).")
        return
    acc = Image.new("RGB", (len(sat), 1)); acc.putdata(sat)
    qa = acc.quantize(colors=5, method=Image.Quantize.MEDIANCUT)
    pa = qa.getpalette()[:15]
    print("\nAccent candidates (saturated pixels only):")
    tot = sum(c for c, _ in qa.getcolors())
    for c, idx in sorted(qa.getcolors(), reverse=True):
        r, g, b = pa[idx * 3: idx * 3 + 3]
        L = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255
        print(f"  #{r:02x}{g:02x}{b:02x}  {100 * c / tot:5.1f}%  L={L:.2f}")


if __name__ == "__main__":
    main()
