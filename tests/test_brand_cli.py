import os, subprocess, sys, tempfile, unittest
from pathlib import Path

import yaml

from helpers import SKILL, isolated_env, make_brand
import brandlib

BRAND = SKILL / "scripts" / "brand.py"


def run(*args, cwd=None):
    return subprocess.run([sys.executable, str(BRAND), *args], capture_output=True, text=True,
                          env=os.environ.copy(), cwd=cwd)


def tokens(md):
    return brandlib.load_tokens(Path(md))


class BrandCliTests(unittest.TestCase):
    def test_list_empty(self):
        with isolated_env():
            r = run("list")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("No brands yet. Create one with: brand.py new <name>", r.stdout)

    def test_new_creates_missing_library_root(self):
        with isolated_env() as e:
            os.environ["BRAND_MOTION_HOME"] = str(e.lib / "deep" / "root")
            r = run("new", "acme")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((e.lib / "deep" / "root" / "brands" / "acme" / "BRANDING.md").is_file())
            out = run("list").stdout
            self.assertIn("* acme", out)
            self.assertIn("(user)", out)

    def test_new_rejects_bad_name(self):
        with isolated_env() as e:
            r = run("new", "Acme Co")
            self.assertEqual(r.returncode, 2)
            self.assertIn("invalid name 'Acme Co'; try 'acme-co'", r.stderr)
            self.assertEqual(list((e.lib).iterdir()), [])

    def test_new_refuses_existing(self):
        with isolated_env():
            self.assertEqual(run("new", "acme").returncode, 0)
            r = run("new", "acme")
            self.assertEqual(r.returncode, 2)
            self.assertIn("already exists", r.stderr)

    def test_new_skeleton_is_renamed_and_valid(self):
        with isolated_env() as e:
            self.assertEqual(run("new", "acme").returncode, 0)
            d = e.lib / "brands" / "acme"
            tk = tokens(d / "BRANDING.md")
            self.assertEqual((tk["name"], tk["wordmark"]), ("acme", "acme"))
            self.assertIn("# shown when no logo file is set", (d / "BRANDING.md").read_text())
            self.assertTrue((d / "fonts" / "DMSans-Variable.ttf").is_file())
            self.assertTrue((d / "fonts" / "DMSans-OFL.txt").is_file())
            self.assertEqual(tk["type"]["fonts"][0]["file"], "fonts/DMSans-Variable.ttf")
            r = run("check", "acme")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("still the Oriel example", r.stdout)

    def test_new_from_imports_assets(self):
        with isolated_env(), tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "shared").mkdir()
            (t / "shared" / "logo.svg").write_text("<svg/>")
            md = make_brand(t / "src", "x")
            text = md.read_text().replace("logo: null ", 'logo: "../../shared/logo.svg"', 1)
            md.write_text(text)
            for arg in (str(md), str(md.parent)):
                name = "from-file" if arg == str(md) else "from-dir"
                r = run("new", name, "--from", arg)
                self.assertEqual(r.returncode, 0, r.stderr)
                d = Path(brandlib.library_dir()) / name
                self.assertEqual(tokens(d / "BRANDING.md")["logo"], "logo.svg")
                self.assertEqual((d / "logo.svg").read_text(), "<svg/>")
                self.assertEqual(tokens(d / "BRANDING.md")["name"], "Oriel")  # not renamed
                self.assertTrue((d / "fonts" / "AnonymousPro-OFL.txt").is_file())

    def test_new_from_missing_source(self):
        with isolated_env():
            r = run("new", "acme", "--from", "/no/such/thing")
            self.assertEqual(r.returncode, 2)
            self.assertIn("/no/such/thing", r.stderr)

    def test_second_brand_not_default(self):
        with isolated_env():
            a = run("new", "acme")
            self.assertIn("default: yes", a.stdout)
            b = run("new", "beta")
            self.assertIn("default: no", b.stdout)
            lst = run("list").stdout
            self.assertIn("* acme", lst)
            self.assertIn("  beta", lst)

    def test_use_sets_default(self):
        with isolated_env() as e:
            run("new", "acme"); run("new", "beta")
            r = run("use", "beta")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("default brand: beta", r.stdout)
            self.assertEqual(yaml.safe_load((e.home / ".brand-motion" / "config.yaml").read_text()), {"default": "beta"})
            self.assertIn("* beta", run("list").stdout)

    def test_use_unknown_errors(self):
        with isolated_env():
            run("new", "acme")
            r = run("use", "nope")
            self.assertEqual(r.returncode, 2)
            self.assertIn("nope", r.stderr)

    def test_path_prints_md(self):
        with isolated_env() as e:
            run("new", "acme"); run("new", "beta")
            self.assertEqual(run("path").stdout.strip(), str((e.lib / "brands" / "acme" / "BRANDING.md").resolve()))
            self.assertEqual(run("path", "beta").stdout.strip(), str((e.lib / "brands" / "beta" / "BRANDING.md").resolve()))

    def test_path_no_default_errors(self):
        with isolated_env() as e:
            make_brand(e.lib / "brands", "acme")
            r = run("path")
            self.assertEqual(r.returncode, 2)
            self.assertIn("no default brand", r.stderr)

    def test_check_exit_codes(self):
        with isolated_env() as e:
            md = make_brand(e.lib / "brands", "good")
            self.assertEqual(run("check", "good").returncode, 0)
            bad = make_brand(e.lib / "brands", "bad", fg="#20205a")
            r = run("check", "bad")
            self.assertEqual(r.returncode, 1)
            self.assertIn("error: ", r.stdout)
            self.assertRegex(r.stdout, r"\d+ errors?")
            self.assertEqual(run("check", str(bad)).returncode, 1)
            self.assertEqual(run("check", "nope").returncode, 2)

    def test_check_default_when_no_name(self):
        with isolated_env():
            run("new", "acme")
            r = run("check")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("ok", r.stdout)


class ParkedFixTests(unittest.TestCase):
    def test_check_unhashable_family_is_error_entry(self):
        with isolated_env() as e:
            md = make_brand(e.lib / "brands", "a")
            text = md.read_text().replace('family: "DM Sans"\n    weight: 700', 'family: ["DM", "Sans"]\n    weight: 700', 1)
            md.write_text(text)
            errors, _ = brandlib.check(md)
            self.assertTrue([x for x in errors if "family" in x], errors)

    def test_load_tokens_non_utf8_is_branderror(self):
        with tempfile.TemporaryDirectory() as t:
            md = Path(t) / "BRANDING.md"
            md.write_bytes(b"```yaml\nname: \xff\xfe\n```")
            with self.assertRaises(brandlib.BrandError) as cm:
                brandlib.load_tokens(md)
            self.assertIn(str(md), str(cm.exception))

    def test_setup_non_utf8_exits_2(self):
        with isolated_env(), tempfile.TemporaryDirectory() as t:
            md = Path(t) / "BRANDING.md"
            md.write_bytes(b"\xff\xfe\x00bad")
            r = subprocess.run([sys.executable, str(SKILL / "scripts" / "setup.py"), "--out", str(Path(t) / "p"),
                                "--brand", str(md)], capture_output=True, text=True, env=os.environ.copy())
            self.assertEqual(r.returncode, 2)
            self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
