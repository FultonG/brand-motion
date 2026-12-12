import os, subprocess, sys, unittest
from pathlib import Path
import tempfile

from helpers import SKILL, isolated_env, make_brand
import brandlib

SETUP = SKILL / "scripts" / "setup.py"


def run_setup(*args, cwd=None):
    return subprocess.run([sys.executable, str(SETUP), *args], capture_output=True, text=True,
                          env=os.environ.copy(), cwd=cwd)


class SetupTests(unittest.TestCase):
    def test_no_brands_unchanged(self):
        with isolated_env(), tempfile.TemporaryDirectory() as t:
            t = Path(t)
            a = run_setup("--out", str(t / "a"), "--template", "showcase")
            b = run_setup("--out", str(t / "b"), "--template", "showcase", "--brand", str(SKILL / "BRANDING.md"))
            self.assertEqual(a.returncode, 0, a.stderr)
            self.assertEqual(b.returncode, 0, b.stderr)
            self.assertEqual((t / "a/brand/brand.css").read_bytes(), (t / "b/brand/brand.css").read_bytes())
            self.assertIn("built-in example", a.stdout)

    def test_uses_default_and_records_it(self):
        with isolated_env() as e, tempfile.TemporaryDirectory() as t:
            make_brand(e.lib / "brands", "acme")
            brandlib.write_default(e.home / ".brand-motion" / "config.yaml", "acme")
            r = run_setup("--out", str(Path(t) / "p"))
            self.assertEqual(r.returncode, 0, r.stderr)
            import yaml
            rec = yaml.safe_load((Path(t) / "p/brand/source.yaml").read_text())
            self.assertEqual(rec, {"name": "acme"})
            self.assertIn("default brand", r.stdout)

    def test_rerun_keeps_project_brand(self):
        with isolated_env() as e, tempfile.TemporaryDirectory() as t:
            make_brand(e.lib / "brands", "acme")
            md = make_brand(e.lib / "brands", "beta")
            md.write_text(md.read_text().replace("name: Oriel", "name: Betaco", 1))
            cfg = e.home / ".brand-motion" / "config.yaml"
            brandlib.write_default(cfg, "acme")
            out = Path(t) / "p"
            self.assertEqual(run_setup("--out", str(out), "--brand", "acme").returncode, 0)
            before = (out / "brand/brand.js").read_text()
            brandlib.write_default(cfg, "beta")
            r = run_setup("--out", str(out))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual((out / "brand/brand.js").read_text(), before)
            self.assertIn("this project's saved brand", r.stdout)

    def test_rerun_with_deleted_recorded_brand_errors(self):
        with isolated_env() as e, tempfile.TemporaryDirectory() as t:
            make_brand(e.lib / "brands", "acme")
            make_brand(e.lib / "brands", "beta")
            out = Path(t) / "p"
            self.assertEqual(run_setup("--out", str(out), "--brand", "acme").returncode, 0)
            import shutil
            shutil.rmtree(e.lib / "brands" / "acme")
            r = run_setup("--out", str(out))
            self.assertEqual(r.returncode, 2)
            self.assertIn("acme", r.stderr)
            self.assertIn("--brand", r.stderr)

    def test_explicit_path_still_works(self):
        with isolated_env() as e, tempfile.TemporaryDirectory() as t:
            md = make_brand(Path(t) / "elsewhere", "x")
            out = Path(t) / "p"
            r = run_setup("--out", str(out), "--brand", str(md))
            self.assertEqual(r.returncode, 0, r.stderr)
            import yaml
            rec = yaml.safe_load((out / "brand/source.yaml").read_text())
            self.assertEqual(rec, {"path": str(md.resolve())})

    def test_unknown_brand_exits_2(self):
        with isolated_env(), tempfile.TemporaryDirectory() as t:
            r = run_setup("--out", str(Path(t) / "p"), "--brand", "nope")
            self.assertEqual(r.returncode, 2)
            self.assertIn("nope", r.stderr)

    def test_brand_card_hidden_from_list(self):
        with isolated_env():
            r = run_setup("--list-templates")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("showcase", r.stdout)
            self.assertNotIn("brand-card", r.stdout)
            self.assertEqual(run_setup("--out", "/dev/null/x", "--template", "nonexistent").returncode != 0, True)


if __name__ == "__main__":
    unittest.main()
