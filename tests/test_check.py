import tempfile, unittest
from pathlib import Path
from unittest import mock

from helpers import SKILL, isolated_env, make_brand
import brandlib
from brandlib import check, contrast, font_installed


def edit(md: Path, old: str, new: str) -> None:
    text = md.read_text(encoding="utf-8")
    assert old in text, old
    md.write_text(text.replace(old, new, 1), encoding="utf-8")


class CheckTests(unittest.TestCase):
    def test_contrast_known_values(self):
        self.assertAlmostEqual(contrast("#000", "#fff"), 21.0, places=2)
        self.assertAlmostEqual(contrast("#777777", "#ffffff"), 4.48, places=2)

    def test_skill_brand_passes(self):
        errors, warnings = check(SKILL / "BRANDING.md")
        self.assertEqual(errors, [])
        self.assertFalse([w for w in warnings if "Oriel" in w])

    def test_low_fg_contrast_is_error(self):
        with isolated_env() as e:
            errors, _ = check(make_brand(e.lib / "brands", "a", fg="#20205a"))
            self.assertTrue([x for x in errors if "dark" in x and "fg" in x], errors)

    def test_low_accent_is_warning_only(self):
        with isolated_env() as e:
            errors, warnings = check(make_brand(e.lib / "brands", "a", accent="#16163f"))
            self.assertEqual(errors, [])
            self.assertTrue([w for w in warnings if "accent" in w], warnings)

    def test_check_hex_forms(self):
        with isolated_env() as e:
            self.assertEqual(check(make_brand(e.lib / "brands", "a", accent="#fff"))[0], [])
            for bad in ("teal", "rgb(1,2,3)"):
                errors, _ = check(make_brand(e.lib / "brands", "b", accent=bad))
                self.assertTrue([x for x in errors if "colors.dark.accent" in x], errors)

    def test_missing_theme_key_is_error(self):
        with isolated_env() as e:
            md = make_brand(e.lib / "brands", "a")
            edit(md, '    neutral: "#4b4b8c"', '    xneutral: "#4b4b8c"')
            errors, _ = check(md)
            self.assertTrue([x for x in errors if "neutral" in x], errors)

    def test_no_tokens_block_is_error_not_raise(self):
        with isolated_env() as e:
            md = e.home / "BRANDING.md"
            md.write_text("# nothing here\n", encoding="utf-8")
            errors, _ = check(md)
            self.assertEqual(len(errors), 1)

    def test_missing_font_file_is_error(self):
        with isolated_env() as e:
            md = make_brand(e.lib / "brands", "a")
            edit(md, "DMSans-Variable.ttf", "Gone.ttf")
            errors, _ = check(md)
            self.assertTrue([x for x in errors if "Gone.ttf" in x], errors)

    def test_missing_logo_file_is_error(self):
        with isolated_env() as e:
            md = make_brand(e.lib / "brands", "a")
            edit(md, "logo: null ", 'logo: "brand-assets/nope.svg" ')
            errors, _ = check(md)
            self.assertTrue([x for x in errors if "nope.svg" in x], errors)

    def test_null_logo_warns(self):
        with isolated_env() as e:
            _, warnings = check(make_brand(e.lib / "brands", "a"))
            self.assertIn("no logo set; the wordmark 'oriel' will be used", warnings)

    def test_unfilled_skeleton_warns(self):
        with isolated_env() as e:
            _, warnings = check(make_brand(e.lib / "brands", "a"))
            self.assertIn("colors are still the Oriel example; fill in this brand's colors", warnings)
            _, warnings = check(make_brand(e.lib / "brands", "b", accent="#ff0000"))
            self.assertFalse([w for w in warnings if "Oriel" in w])

    def test_font_license_missing_warns(self):
        with isolated_env() as e:
            md = make_brand(e.lib / "brands", "a")
            for f in (md.parent / "brand-assets/fonts").glob("*OFL*"):
                f.unlink()
            _, warnings = check(md)
            self.assertTrue([w for w in warnings if "license" in w.lower() and "DMSans" in w], warnings)

    def test_unbundled_missing_font_warns(self):
        with isolated_env() as e:
            md = make_brand(e.lib / "brands", "a")
            edit(md, 'family: "Anonymous Pro"\n  sizes', 'family: "Zzz Nonexistent"\n  sizes')
            with mock.patch.object(brandlib, "font_installed", return_value=False):
                _, warnings = check(md)
            self.assertTrue([w for w in warnings if "Zzz Nonexistent" in w], warnings)


class FontInstalledTests(unittest.TestCase):
    def test_font_installed_mac_fallback(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "DMSans-Bold.ttf").write_bytes(b"")
            with mock.patch.object(brandlib.shutil, "which", return_value=None), \
                 mock.patch.object(brandlib, "FONT_DIRS", [Path(t)]):
                self.assertIs(font_installed("DM Sans"), True)
                self.assertIs(font_installed("Nope Sans"), False)
            with mock.patch.object(brandlib.shutil, "which", return_value=None), \
                 mock.patch.object(brandlib, "FONT_DIRS", []):
                self.assertIsNone(font_installed("DM Sans"))


class ParkedFixTests(unittest.TestCase):
    def test_unknown_error_format(self):
        with isolated_env() as e:
            make_brand(e.lib / "brands", "acme")
            with self.assertRaisesRegex(brandlib.BrandError, r"^unknown brand 'nope'.*BRANDING\.md path.*Available: acme"):
                brandlib.resolve("nope")

    def test_malformed_yaml_names_file(self):
        with isolated_env() as e:
            cfg = e.home / ".brand-motion" / "config.yaml"
            cfg.parent.mkdir()
            cfg.write_text("default: [unclosed\n", encoding="utf-8")
            with self.assertRaisesRegex(brandlib.BrandError, "config.yaml"):
                brandlib.read_default(cfg)
            cfg.write_text("- a\n- b\n", encoding="utf-8")
            with self.assertRaisesRegex(brandlib.BrandError, "config.yaml"):
                brandlib.read_default(cfg)
            proj = e.home / "proj"
            (proj / "brand").mkdir(parents=True)
            (proj / "brand" / "source.yaml").write_text("just a string\n", encoding="utf-8")
            with self.assertRaisesRegex(brandlib.BrandError, "source.yaml"):
                brandlib.resolve(None, proj)
            md = e.home / "BRANDING.md"
            md.write_text("```yaml\n- a\n- b\n```\n", encoding="utf-8")
            with self.assertRaisesRegex(brandlib.BrandError, "BRANDING.md"):
                brandlib.load_tokens(md)
            md.write_text("```yaml\nkey: [oops\n```\n", encoding="utf-8")
            with self.assertRaisesRegex(brandlib.BrandError, "BRANDING.md"):
                brandlib.load_tokens(md)

    def test_make_brand_unmatched_override_raises(self):
        with isolated_env() as e:
            with self.assertRaises(ValueError):
                make_brand(e.lib / "brands", "a", nokey="#000000")

    def test_check_never_raises(self):
        with isolated_env() as e:
            md = make_brand(e.lib / "brands", "a")
            bad = e.home / "bad.md"
            bad.write_bytes(b"```yaml\ncolors: \xff\xfe\n```\n")
            errors, _ = check(bad)
            self.assertTrue(errors)
            edit(md, "logo:", "logo: 5 #")
            errors, _ = check(md)
            self.assertTrue([x for x in errors if "logo" in x], errors)
            md2 = make_brand(e.lib / "brands", "b")
            text = md2.read_text(encoding="utf-8")
            md2.write_text(text.replace('file: "brand-assets/fonts/DMSans-Variable.ttf"', "file: 7", 1), encoding="utf-8")
            errors, _ = check(md2)
            self.assertTrue([x for x in errors if "file" in x], errors)
