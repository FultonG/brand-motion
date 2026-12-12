import unittest
from pathlib import Path

from helpers import SKILL, isolated_env, make_brand
import brandlib
from brandlib import BrandError, resolve


class ResolveTests(unittest.TestCase):
    def test_fallback_when_no_brands(self):
        with isolated_env():
            r = resolve(None)
            self.assertEqual(r.origin, "fallback")
            self.assertEqual(r.md, SKILL / "BRANDING.md")

    def test_name_resolves_in_user_library(self):
        with isolated_env() as e:
            make_brand(e.lib / "brands", "acme")
            r = resolve("acme")
            self.assertEqual((r.name, r.origin), ("acme", "name"))

    def test_path_wins_over_name(self):
        with isolated_env() as e:
            md = make_brand(e.lib / "brands", "acme")
            r = resolve(str(md))
            self.assertEqual((r.origin, r.md), ("path", md))

    def test_folder_path_uses_branding_md(self):
        with isolated_env() as e:
            md = make_brand(e.lib / "brands", "acme")
            self.assertEqual(resolve(str(md.parent)).md, md)

    def test_unknown_name_lists_available(self):
        with isolated_env() as e:
            make_brand(e.lib / "brands", "acme")
            with self.assertRaisesRegex(BrandError, "Available: acme"):
                resolve("nope")

    def test_unknown_with_no_brands(self):
        with isolated_env():
            with self.assertRaisesRegex(BrandError, "No brands set up yet"):
                resolve("nope")

    def test_folder_without_branding_md_falls_through_to_name(self):
        with isolated_env() as e:
            make_brand(e.lib / "brands", "acme")
            (Path(e.home) / "acme").mkdir()
            import os
            cwd = os.getcwd()
            os.chdir(e.home)
            try:
                self.assertEqual(resolve("acme").origin, "name")
            finally:
                os.chdir(cwd)

    def test_default_used(self):
        with isolated_env() as e:
            make_brand(e.lib / "brands", "acme")
            brandlib.write_default(e.home / ".brand-motion" / "config.yaml", "acme")
            r = resolve(None)
            self.assertEqual((r.name, r.origin), ("acme", "default"))

    def test_brands_but_no_default_errors(self):
        with isolated_env() as e:
            make_brand(e.lib / "brands", "acme")
            make_brand(e.lib / "brands", "beta")
            with self.assertRaisesRegex(BrandError, "acme, beta"):
                resolve(None)

    def test_default_naming_deleted_brand_errors(self):
        with isolated_env() as e:
            make_brand(e.lib / "brands", "acme")
            brandlib.write_default(e.home / ".brand-motion" / "config.yaml", "gone")
            with self.assertRaisesRegex(BrandError, "brand.py use"):
                resolve(None)

    def test_project_record_beats_default(self):
        with isolated_env() as e:
            make_brand(e.lib / "brands", "acme")
            make_brand(e.lib / "brands", "beta")
            brandlib.write_default(e.home / ".brand-motion" / "config.yaml", "acme")
            proj = e.home / "proj"
            (proj / "brand").mkdir(parents=True)
            (proj / "brand" / "source.yaml").write_text("name: beta\n")
            r = resolve(None, proj)
            self.assertEqual((r.name, r.origin), ("beta", "project"))

    def test_project_record_missing_brand_errors(self):
        with isolated_env() as e:
            make_brand(e.lib / "brands", "acme")
            proj = e.home / "proj"
            (proj / "brand").mkdir(parents=True)
            (proj / "brand" / "source.yaml").write_text("name: gone\n")
            with self.assertRaisesRegex(BrandError, "gone.*--brand <name\\|path>"):
                resolve(None, proj)

    def test_project_record_path(self):
        with isolated_env() as e:
            md = make_brand(e.lib / "brands", "acme")
            proj = e.home / "proj"
            (proj / "brand").mkdir(parents=True)
            (proj / "brand" / "source.yaml").write_text(f"path: {md}\n")
            r = resolve(None, proj)
            self.assertEqual((r.md, r.origin), (md, "project"))

    def test_explicit_beats_project_record(self):
        with isolated_env() as e:
            make_brand(e.lib / "brands", "acme")
            make_brand(e.lib / "brands", "beta")
            proj = e.home / "proj"
            (proj / "brand").mkdir(parents=True)
            (proj / "brand" / "source.yaml").write_text("name: beta\n")
            r = resolve("acme", proj)
            self.assertEqual((r.name, r.origin), ("acme", "name"))

    def test_bundled_used_when_user_library_empty(self):
        with isolated_env() as e:
            make_brand(e.bundled, "oriel")
            (e.bundled / "config.yaml").write_text("default: oriel\n")
            self.assertEqual(brandlib.active_library()[2], "bundled")
            r = resolve(None)
            self.assertEqual((r.name, r.origin), ("oriel", "default"))

    def test_user_library_wins_over_bundled(self):
        with isolated_env() as e:
            make_brand(e.bundled, "oriel")
            make_brand(e.lib / "brands", "acme")
            self.assertEqual(brandlib.active_library()[2], "user")

    def test_default_is_per_user_not_shared(self):
        with isolated_env() as e:
            make_brand(e.lib / "brands", "acme")
            _, cfg, _ = brandlib.active_library()
            self.assertEqual(cfg, e.home / ".brand-motion" / "config.yaml")
            brandlib.write_default(cfg, "acme")
            self.assertTrue(cfg.exists())
            self.assertFalse((e.lib / "config.yaml").exists())
            self.assertEqual(brandlib.read_default(cfg), "acme")


class NameTests(unittest.TestCase):
    def test_valid_name(self):
        for ok in ("acme", "acme-2"):
            self.assertTrue(brandlib.valid_name(ok), ok)
        for bad in ("Acme", "acme co", "-x", ""):
            self.assertFalse(brandlib.valid_name(bad), bad)
        self.assertEqual(brandlib.slugify("Acme Co"), "acme-co")


class LoadTokensTests(unittest.TestCase):
    def test_loads_skill_branding(self):
        self.assertIn("colors", brandlib.load_tokens(SKILL / "BRANDING.md"))

    def test_missing_block_raises(self):
        with isolated_env() as e:
            p = e.home / "x.md"
            p.write_text("no yaml here")
            with self.assertRaisesRegex(BrandError, "No ```yaml tokens block"):
                brandlib.load_tokens(p)

    def test_missing_key_raises(self):
        with isolated_env() as e:
            p = e.home / "x.md"
            p.write_text("```yaml\ncolors: {}\n```\n")
            with self.assertRaisesRegex(BrandError, "missing 'type'"):
                brandlib.load_tokens(p)


if __name__ == "__main__":
    unittest.main()
