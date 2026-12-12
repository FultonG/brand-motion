#!/usr/bin/env python3
"""Render a brand-motion video.html to stills or MP4.

Stills (check the look before a full render):
    python3 render.py project/video.html --stills            # one frame near the end of each scene
    python3 render.py project/video.html --stills 1.2,7.5    # specific times (seconds)

Full render:
    python3 render.py project/video.html --out video.mp4 [--audio music.mp3] [--scenes id1,id2] [--workers 2]

Each scene is encoded to its own file in <out>_scenes/ and joined with the concat demuxer (-c copy),
so --scenes re-renders only the named scenes and reuses the rest. Fade transitions live inside the
outgoing scene's file. Needs: playwright (chromium), ffmpeg.
"""
import argparse, asyncio, json, os, shutil, subprocess, sys
from pathlib import Path

from playwright.async_api import async_playwright


def chrome_path():
    for p in ("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"):
        if os.path.exists(p):
            return p
    return None  # fall back to Playwright's bundled chromium


async def open_page(browser, html, tl=None, scale=1.0):
    ctx = await browser.new_context(viewport={"width": tl["width"] if tl else 1920, "height": tl["height"] if tl else 1080}, device_scale_factor=scale)
    page = await ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    await page.goto(Path(html).resolve().as_uri() + "?render=1")
    await page.wait_for_function("window.__ready !== undefined", timeout=15000)
    await page.evaluate("window.__ready")
    if errors:
        print("page errors:\n  " + "\n  ".join(errors), file=sys.stderr)
    return page


async def get_timeline(browser, html):
    page = await open_page(browser, html)
    tl = await page.evaluate("window.__timeline")
    await page.context.close()
    if not tl or not tl.get("scenes"):
        sys.exit("No scenes found: does video.html call Video.start()?")
    return tl


async def snap(page, t, path):
    await page.evaluate(f"window.__seek({t})")
    await page.screenshot(path=str(path), type="jpeg", quality=92)


async def render_scene(browser, html, tl, sc, outdir, idx, crf, scale):
    page = await open_page(browser, html, tl, scale)
    fps = tl["fps"]
    n = max(1, round(sc["dur"] * fps))
    final = outdir / f"{idx:02d}_{sc['id']}.mp4"
    tmp = outdir / f"{idx:02d}_{sc['id']}.part.mp4"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p", "-r", str(fps)]
    if scale != 1.0:
        cmd += ["-vf", f"scale={tl['width']}:{tl['height']}:flags=lanczos"]
    cmd += [str(tmp)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(n):
        t = sc["start"] + f / fps
        await page.evaluate(f"window.__seek({t})")
        buf = await page.screenshot(type="jpeg", quality=92)
        proc.stdin.write(buf)
    proc.stdin.close()
    rc = proc.wait()
    await page.context.close()
    if rc != 0:
        sys.exit(f"ffmpeg failed on scene {sc['id']}")
    tmp.rename(final)
    print(f"  scene {idx:02d} {sc['id']}: {n} frames")
    return final


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("--out", default=None)
    ap.add_argument("--stills", nargs="?", const="auto", default=None)
    ap.add_argument("--still-dir", default=None)
    ap.add_argument("--scenes", default=None, help="comma-separated scene ids to re-render")
    ap.add_argument("--audio", default=None)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--crf", type=int, default=18)
    a = ap.parse_args()

    html = Path(a.html).resolve()
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=chrome_path(), args=["--disable-gpu", "--font-render-hinting=none", "--disable-background-networking", "--disable-component-update", "--no-first-run"])
        tl = await get_timeline(browser, html)
        print(f"timeline: {len(tl['scenes'])} scenes, {tl['duration']:.2f}s, {tl['width']}x{tl['height']}@{tl['fps']}")

        if a.stills:
            sd = Path(a.still_dir or html.parent / "stills"); sd.mkdir(parents=True, exist_ok=True)
            if a.stills == "auto":
                times = [(s["id"], s["start"] + max(0, s["dur"] - 0.5)) for s in tl["scenes"]]
            else:
                times = [(f"t{float(x):.2f}", float(x)) for x in a.stills.split(",")]
            page = await open_page(browser, html, tl)
            for i, (name, t) in enumerate(times):
                path = sd / f"{i:02d}_{name}.jpg"
                await snap(page, t, path)
                print(f"  {path}  (t={t:.2f}s)")
            await browser.close()
            return

        out = Path(a.out or html.parent / "video.mp4").resolve()
        sdir = out.with_name(out.stem + "_scenes"); sdir.mkdir(parents=True, exist_ok=True)
        want = set(a.scenes.split(",")) if a.scenes else None
        jobs = []
        for i, sc in enumerate(tl["scenes"]):
            final = sdir / f"{i:02d}_{sc['id']}.mp4"
            if want is None or sc["id"] in want or not final.exists():
                jobs.append((i, sc))
        # drop stale files from a previous storyboard
        keep = {f"{i:02d}_{sc['id']}.mp4" for i, sc in enumerate(tl["scenes"])}
        for f in sdir.glob("*.mp4"):
            if f.name not in keep:
                f.unlink()

        q = asyncio.Queue()
        for j in jobs:
            q.put_nowait(j)

        async def worker():
            while not q.empty():
                i, sc = await q.get()
                await render_scene(browser, html, tl, sc, sdir, i, a.crf, 1.0)

        await asyncio.gather(*[worker() for _ in range(max(1, min(a.workers, len(jobs) or 1)))])
        await browser.close()

    lst = sdir / "concat.txt"
    names = [sdir / f"{i:02d}_{sc['id']}.mp4" for i, sc in enumerate(tl["scenes"])]
    lst.write_text("".join(f"file '{n}'\n" for n in names))
    tmp = out.with_name(out.stem + ".part.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst)]
    if a.audio:
        cmd += ["-i", a.audio, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest"]
    else:
        cmd += ["-c", "copy"]
    cmd += ["-movflags", "+faststart", str(tmp)]
    if subprocess.run(cmd).returncode != 0:
        sys.exit("concat failed")
    tmp.rename(out)
    print(f"wrote {out}")


if __name__ == "__main__":
    asyncio.run(main())
