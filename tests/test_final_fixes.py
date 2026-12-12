import os, shutil, stat, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path

import yaml

from helpers import SKILL, isolated_env, make_brand
import brandlib
from test_show import REAL_BROWSERS, can_render

BRAND = SKILL / "scripts" / "brand.py"
SETUP = SKILL / "scripts" / "setup.py"


def run(*args, script=BRAND, env_extra=None):
    env = os.environ.copy()
    env.setdefault("PLAYWRIGHT_BROWSERS_PATH", REAL_BROWSERS)
    env.update(env_extra or {})
    return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, env=env)


def bundled_two(e):
    make_brand(e.bundled, "acme")
    make_brand(e.bundled, "beta", accent="#336699")
    brandlib.write_default(e.bundled / "config.yaml", "beta")


class AdoptBundledTests(unittest.TestCase):
    def test_new_copies_bundled_first(self):
        with isolated_env() as e:
            bundled_two(e)
            r = run("new", "gamma")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("copied 2 bundled brands into", r.stdout)
            self.assertIn("default: no", r.stdout)
            lst = run("list").stdout
            for n in ("acme", "beta", "gamma"):
                self.assertIn(n, lst)
            self.assertIn("* beta", lst)
            self.assertIn("(user)", lst)

    def test_package_after_new_has_all_three(self):
        with isolated_env() as e, tempfile.TemporaryDirectory() as t:
            bundled_two(e)
            run("new", "gamma")
            z = Path(t) / "s.zip"
            self.assertEqual(run("package", "--out", str(z)).returncode, 0)
            n = zipfile.ZipFile(z).namelist()
            for b in ("acme", "beta", "gamma"):
                self.assertIn(f"brand-motion/brands/{b}/BRANDING.md", n)
            cfg = yaml.safe_load(zipfile.ZipFile(z).read("brand-motion/brands/config.yaml"))
            self.assertEqual(cfg, {"default": "beta"})

    def test_adopt_noop_when_user_has_brands_or_no_bundled(self):
        with isolated_env() as e:
            self.assertEqual(brandlib.adopt_bundled(), [])
            bundled_two(e)
            make_brand(e.lib / "brands", "mine")
            self.assertEqual(brandlib.adopt_bundled(), [])
            self.assertEqual(brandlib.list_brands(e.lib / "brands"), ["mine"])

    def test_package_warns_about_omitted_bundled(self):
        with isolated_env() as e, tempfile.TemporaryDirectory() as t:
            bundled_two(e)
            make_brand(e.lib / "brands", "gamma")
            z = Path(t) / "s.zip"
            r = run("package", "--out", str(z))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertRegex(r.stdout, r"warning: .*acme.*beta|warning: .*beta.*acme")

    def test_path_in_readonly_bundled_adopts(self):
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            self.skipTest("root ignores permissions")
        with isolated_env() as e:
            bundled_two(e)
            os.chmod(e.bundled, stat.S_IRUSR | stat.S_IXUSR)
            try:
                r = run("path", "acme")
                self.assertEqual(r.returncode, 0, r.stderr)
                want = (e.lib / "brands" / "acme" / "BRANDING.md").resolve()
                self.assertEqual(r.stdout.strip(), str(want))
                self.assertEqual(brandlib.list_brands(e.lib / "brands"), ["acme", "beta"])
                self.assertIn("* beta", run("list").stdout)
            finally:
                os.chmod(e.bundled, stat.S_IRWXU)

    def test_path_in_writable_bundled_unchanged(self):
        with isolated_env() as e:
            bundled_two(e)
            r = run("path", "acme")
            self.assertEqual(r.stdout.strip(), str((e.bundled / "acme" / "BRANDING.md").resolve()))
            self.assertEqual(brandlib.list_brands(e.lib / "brands"), [])


class NewFromCheckTests(unittest.TestCase):
    def test_new_from_broken_keeps_folder_not_default(self):
        with isolated_env() as e, tempfile.TemporaryDirectory() as t:
            md = make_brand(Path(t), "src", fg="#222222", bg="#202020")
            r = run("new", "bad", "--from", str(md))
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertIn("error: ", r.stdout)
            self.assertIn(str(e.lib / "brands" / "bad"), r.stdout)
            self.assertTrue((e.lib / "brands" / "bad" / "BRANDING.md").is_file())
            self.assertFalse((e.home / ".brand-motion" / "config.yaml").exists())

    def test_new_from_good_prints_warnings_and_defaults(self):
        with isolated_env() as e, tempfile.TemporaryDirectory() as t:
            md = make_brand(Path(t), "src")
            r = run("new", "ok", "--from", str(md))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("warning: ", r.stdout)  # still the Oriel colors
            self.assertIn("default: yes", r.stdout)


class ShowFormatTests(unittest.TestCase):
    @unittest.skipUnless(can_render(), "needs playwright and ffmpeg")
    def test_vertical_brand_card_is_1920_wide(self):
        from PIL import Image
        with isolated_env() as e, tempfile.TemporaryDirectory() as out:
            md = make_brand(e.lib / "brands", "tall")
            md.write_text(md.read_text().replace("width: 1920", "width: 1080").replace("height: 1080", "height: 1920"))
            png = Path(out) / "c.png"
            r = run("show", "tall", "--out", str(png))
            self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
            with Image.open(png) as im:
                self.assertEqual(im.size, (1920, 2160))


class PackageIncludeListTests(unittest.TestCase):
    def test_stray_root_files_excluded(self):
        # work on a throwaway copy of the skill so the real checkout is never touched
        with isolated_env() as e, tempfile.TemporaryDirectory() as t:
            make_brand(e.lib / "brands", "acme")
            skill = Path(t) / "skill"
            shutil.copytree(SKILL, skill, ignore=shutil.ignore_patterns(".git", ".superpowers", "__pycache__"))
            for name in (".env", "brand-card-x.png", "stray-notes.txt"):
                (skill / name).write_text("x")
            (skill / ".venvtest").mkdir()
            (skill / ".venvtest" / "f").write_text("x")
            z = Path(t) / "s.zip"
            self.assertEqual(run("package", "--out", str(z), script=skill / "scripts" / "brand.py").returncode, 0)
            n = zipfile.ZipFile(z).namelist()
            for bad in (".env", "brand-card-x.png", "stray-notes.txt", ".venvtest"):
                self.assertFalse([x for x in n if bad in x], bad)
            for good in ("SKILL.md", "README.md", "scripts/brand.py", "runtime/motion.js", "templates/showcase.html"):
                self.assertIn("brand-motion/" + good, n)


class MiscFixTests(unittest.TestCase):
    def test_oserror_exits_2_without_traceback(self):
        with isolated_env() as e:
            r = run("new", "acme", env_extra={"BRAND_MOTION_HOME": "/dev/null/x"})
            self.assertEqual(r.returncode, 2, r.stderr)
            self.assertIn("error:", r.stderr)
            self.assertNotIn("Traceback", r.stderr)

    def test_unknown_template_hides_brand_card(self):
        with isolated_env(), tempfile.TemporaryDirectory() as t:
            r = run("--out", str(Path(t) / "p"), "--template", "nonexistent", script=SETUP)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("showcase", r.stderr)
            self.assertNotIn("brand-card", r.stderr)

    def test_fallback_recorded_without_path(self):
        with isolated_env() as e, tempfile.TemporaryDirectory() as t:
            out = Path(t) / "p"
            self.assertEqual(run("--out", str(out), script=SETUP).returncode, 0)
            self.assertEqual(yaml.safe_load((out / "brand" / "source.yaml").read_text()), {"fallback": True})
            before = (out / "brand" / "brand.js").read_text()
            make_brand(e.lib / "brands", "acme", accent="#336699")
            brandlib.write_default(e.home / ".brand-motion" / "config.yaml", "acme")
            r = run("--out", str(out), script=SETUP)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual((out / "brand" / "brand.js").read_text(), before)
            self.assertIn("saved brand", r.stdout)
            # the marker survives re-runs instead of turning into the skill's absolute path
            self.assertEqual(yaml.safe_load((out / "brand" / "source.yaml").read_text()), {"fallback": True})

    def test_bad_type_values_are_errors_not_crashes(self):
        with isolated_env() as e:
            md = make_brand(e.lib / "brands", "a")
            good = md.read_text()
            import re
            for repl in ("type: 5", 'type: "x"'):
                text = re.sub(r"^type:\n(?:[ \t].*\n|\n)*", repl + "\n", good, count=1, flags=re.M)
                self.assertNotEqual(text, good)
                md.write_text(text)
                errors, _ = brandlib.check(md)
                self.assertTrue([x for x in errors if "type" in x], errors)
                with self.assertRaises(brandlib.BrandError):
                    brandlib.copy_brand(md, e.lib / "out")
            md.write_text(re.sub(r"^  fonts:.*\n(?:    - .*\n)+", "  fonts: 5\n", good, count=1, flags=re.M))
            self.assertNotEqual(md.read_text(), good)
            errors, _ = brandlib.check(md)
            self.assertTrue([x for x in errors if "fonts" in x], errors)
            with self.assertRaises(brandlib.BrandError):
                brandlib.copy_brand(md, e.lib / "out2")


if __name__ == "__main__":
    unittest.main()
