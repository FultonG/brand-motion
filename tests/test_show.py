import os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

from helpers import SKILL, isolated_env, make_brand

BRAND = SKILL / "scripts" / "brand.py"


# Playwright finds its browsers under the real HOME; isolated_env swaps HOME, so pin the path first.
REAL_BROWSERS = os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or str(
    Path.home() / ("Library/Caches/ms-playwright" if sys.platform == "darwin" else ".cache/ms-playwright"))


def run(*args):
    env = os.environ.copy()
    env.setdefault("PLAYWRIGHT_BROWSERS_PATH", REAL_BROWSERS)
    return subprocess.run([sys.executable, str(BRAND), *args], capture_output=True, text=True, env=env)


def can_render():
    try:
        import playwright  # noqa: F401
    except ImportError:
        return False
    return shutil.which("ffmpeg") is not None


class ShowTests(unittest.TestCase):
    @unittest.skipUnless(can_render(), "needs playwright and ffmpeg")
    def test_show_writes_card(self):
        from PIL import Image
        with isolated_env() as e, tempfile.TemporaryDirectory() as out:
            make_brand(e.lib / "brands", "acme")
            png = Path(out) / "card.png"
            r = run("show", "acme", "--out", str(png))
            self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
            self.assertTrue(png.is_file())
            with Image.open(png) as im:
                self.assertEqual(im.size, (1920, 2160))

    def test_show_stops_on_errors(self):
        with isolated_env() as e, tempfile.TemporaryDirectory() as out:
            make_brand(e.lib / "brands", "bad", fg="#fefefe", bg="#ffffff")
            png = Path(out) / "card.png"
            r = run("show", "bad", "--out", str(png))
            self.assertEqual(r.returncode, 1, r.stderr + r.stdout)
            self.assertFalse(png.exists())


if __name__ == "__main__":
    unittest.main()
