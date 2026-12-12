import os, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path

import yaml

from helpers import SKILL, isolated_env, make_brand
import brandlib

BRAND = SKILL / "scripts" / "brand.py"


def run(*args, cwd=None):
    return subprocess.run([sys.executable, str(BRAND), *args], capture_output=True, text=True,
                          env=os.environ.copy(), cwd=cwd)


class PackageTests(unittest.TestCase):
    def setUp(self):
        self._ctx = isolated_env()
        self.e = self._ctx.__enter__()
        self.addCleanup(self._ctx.__exit__, None, None, None)
        self._out = tempfile.TemporaryDirectory()
        self.addCleanup(self._out.cleanup)
        self.zip = Path(self._out.name) / "s.zip"

    def two(self):
        make_brand(self.e.lib / "brands", "acme")
        make_brand(self.e.lib / "brands", "beta", accent="#336699")
        brandlib.write_default(self.e.home / ".brand-motion" / "config.yaml", "beta")

    def names(self):
        return zipfile.ZipFile(self.zip).namelist()

    def test_package_contents(self):
        self.two()
        r = run("package", "--out", str(self.zip))
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertIn("Upload it in Claude desktop", r.stdout)
        n = self.names()
        for want in ("brand-motion/SKILL.md", "brand-motion/brands/acme/BRANDING.md",
                     "brand-motion/brands/acme/fonts/DMSans-Variable.ttf",
                     "brand-motion/brands/beta/BRANDING.md", "brand-motion/brands/config.yaml"):
            self.assertIn(want, n)
        cfg = yaml.safe_load(zipfile.ZipFile(self.zip).read("brand-motion/brands/config.yaml"))
        self.assertEqual(cfg, {"default": "beta"})
        self.assertTrue(all(x.startswith("brand-motion/") for x in n))
        bad = ("/.git/", "/docs/", "/tests/", "__pycache__", ".mp4", ".zip", ".superpowers", ".DS_Store")
        self.assertEqual([x for x in n if any(b in x for b in bad)], [])

    def test_package_selected_only(self):
        self.two()
        r = run("package", "acme", "--out", str(self.zip))
        self.assertEqual(r.returncode, 0, r.stderr)
        n = self.names()
        self.assertIn("brand-motion/brands/acme/BRANDING.md", n)
        self.assertFalse([x for x in n if "/brands/beta/" in x])
        cfg = yaml.safe_load(zipfile.ZipFile(self.zip).read("brand-motion/brands/config.yaml"))
        self.assertEqual(cfg, {"default": "acme"})

    def test_package_without_brands_errors(self):
        r = run("package", "--out", str(self.zip))
        self.assertEqual(r.returncode, 2)
        self.assertFalse(self.zip.exists())

    def test_package_unknown_name_errors(self):
        self.two()
        r = run("package", "nope", "--out", str(self.zip))
        self.assertEqual(r.returncode, 2)
        self.assertIn("nope", r.stderr)
        self.assertFalse(self.zip.exists())

    def test_package_refuses_failing_brand(self):
        self.two()
        make_brand(self.e.lib / "brands", "bad", fg="#222222", bg="#202020")
        r = run("package", "--out", str(self.zip))
        self.assertEqual(r.returncode, 1)
        self.assertIn("bad", r.stdout)
        self.assertFalse(self.zip.exists())

    def test_packaged_skill_resolves_bundled(self):
        self.two()
        self.assertEqual(run("package", "--out", str(self.zip)).returncode, 0)
        with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as empty:
            zipfile.ZipFile(self.zip).extractall(t)
            skill = Path(t) / "brand-motion"
            env = os.environ.copy()
            env.pop("BRAND_MOTION_BUNDLED_DIR", None)
            env.update(HOME=empty, BRAND_MOTION_HOME=empty)
            r = subprocess.run([sys.executable, str(skill / "scripts" / "setup.py"),
                                "--out", str(Path(t) / "proj")], capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("default brand", r.stdout)
            self.assertIn("beta", r.stdout)
            self.assertNotIn(str(self.e.lib), r.stdout)
            src = yaml.safe_load((Path(t) / "proj" / "brand" / "source.yaml").read_text())
            self.assertEqual(src.get("name"), "beta")


class CopyBrandFixTests(unittest.TestCase):
    def test_rename_quotes_non_string_values(self):
        with isolated_env() as e:
            for name in ("2024", "yes", "null", "1e3", "a: b"):
                md = brandlib.copy_brand(SKILL / "BRANDING.md", e.lib / "x" / name.replace(" ", "_"), name)
                tk = brandlib.load_tokens(md)
                self.assertEqual(tk["name"], name)
                self.assertEqual(tk["wordmark"], name)

    def test_license_not_duplicated(self):
        with isolated_env() as e:
            src = make_brand(e.lib, "a")
            dest = e.lib / "out"
            orig = brandlib.shutil.copy2
            seen = []
            brandlib.shutil.copy2 = lambda s, d, *a, **k: (seen.append(str(d)), orig(s, d, *a, **k))[1]
            try:
                brandlib.copy_brand(src, dest)
            finally:
                brandlib.shutil.copy2 = orig
            self.assertEqual(len(seen), len(set(seen)))


if __name__ == "__main__":
    unittest.main()
